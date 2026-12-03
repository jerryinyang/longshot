"""Phase 5 — causal historical replay of Model A1 (standalone almost-surebet yield engine) on the trade tape.

Run (server): python -m longshot.track_a.replay            (writes {OUT}/phase5/a1_positions_<variant>.parquet + a1_summary.csv)
Simulation only: replays public prints; nothing here can place an order.

Causality contract (rule 3; unit-tested in tests/test_track_a_replay.py):
  DECIDE at t0 (00:00 UTC daily grid) from taker prints with ts <  t0 : favorite side, bid/ask proxies, 72h
         stability, cumulative share volume, scheduled-clock distance, expected-yield gate.
  FILL   only from taker prints with  ts >  t0 inside the order's life.
Execution model (tape-based, no historical book):
  passive  resting bid b = min(bid_proxy + tick, ask_proxy - tick) on the favorite token, alive 24h. Filled ONLY by
           taker flow that traded STRICTLY THROUGH b on the favorite-bid side (rule 9); flow printed exactly at b
           counts with weight `touch` (0 by default), and we take at most `participation` of that volume.
  taker    marketable limit at ask_proxy + tick, alive 1h; fills at the VWAP of favorite-ask-side prints at or
           below the limit, at most `participation` of that volume, plus fee = rate * p * (1 - p) per share.
Sizing     fraction of a fixed bankroll B: min(lam * Kelly, per-order cap) further limited by the per-event cap, the
           (scheduled week x category) cluster cap and the total-open cap. Capital is locked from fill until the
           realised resolution (closedTime) — the realised clock is used for capital accounting only (rule 1).
Edge model p_hat = price * (1 + edge_hat[band]) with edge_hat estimated on TRAIN-period fills only (entries before
SPLIT) that pass the same ex-ante filter; TEST-period results are therefore out-of-sample.
"""
from __future__ import annotations

import argparse
import heapq
import os

import numpy as np
import pandas as pd

from .common import DATA, OUT, WEEK, BANDS, BAND_LABELS, band_of, lock_split, market_type, twoway_boot
from .rules import BAD_CATS, SPLIT

DAY = 86400
DEFAULTS = dict(
    mode="passive", lo=0.90, hi=0.995, min_tts_h=24.0, max_tts_h=None, stable_h=72, stable_px=0.85, min_cumvol=10_000.0,
    bad_cats=BAD_CATS, bad_types=(), hurdle=0.10, participation=0.20, touch=0.0, life_h=24.0, taker_life_h=1.0,
    bankroll=100_000.0, lam=0.25, cap_order=0.01, cap_event=0.02, cap_cluster=0.10, cap_open=1.0, min_order_usd=10.0,
    use_filter=True,
)
_CACHE: dict = {}


def tick_of(px):
    return np.where(np.asarray(px) > 0.96, 0.001, 0.01)


def load():
    if _CACHE:
        return _CACHE
    m = pd.read_parquet(f"{DATA}/markets.parquet").set_index("mkt")
    m["mtype"] = [market_type(q, c) for q, c in zip(m.question, m.category)]
    t = pd.read_parquet(f"{DATA}/tape.parquet", columns=["mkt", "ts", "price", "size", "oi", "buy", "taker"])
    t = t[t.taker & (t.price > 0) & (t.price < 1)]            # one row per taker action: no double counting
    t["p0"] = np.where(t.oi == 0, t.price, 1 - t.price).astype("float64")
    t["hit_bid0"] = (t.oi == 0) ^ t.buy.to_numpy()            # taker SELL 0 or taker BUY 1 -> outcome-0 bid side
    tape = {k: (g.ts.to_numpy(), g.p0.to_numpy(), g["size"].to_numpy(float), g.hit_bid0.to_numpy())
            for k, g in t.groupby("mkt", sort=False)}
    _CACHE.update(m=m, tape=tape)
    return _CACHE


def lag_table(m: pd.DataFrame) -> dict:
    """Median settlement lag (days) per category from markets whose scheduled clock is before SPLIT (train only)."""
    tr = m[(m.sched_ts < SPLIT) & (m.end_date_ts > 0)]
    lag = ((tr.closed_time_ts - tr.end_date_ts).clip(lower=0) / DAY).groupby(tr.category).median()
    return lag.to_dict()


def edge_table(P: dict) -> dict:
    """Train-only edge per band, shrunk toward the pooled train edge (weight n_events / (n_events + 30))."""
    f = pd.read_parquet(f"{OUT}/stage2/favs_feat.parquet")
    m = load()["m"]
    f = f[(f.ts < SPLIT) & (f.closed_time_ts < SPLIT) & (f.price >= P["lo"] - 1e-9)]   # resolved before the split only
    if P["use_filter"]:
        keep = (~f.category.isin(P["bad_cats"])) & (f.tts_h >= P["min_tts_h"]) & (f.lo72 >= P["stable_px"]) & (f.cumvol_sh >= P["min_cumvol"])
        if P["bad_types"]:
            keep &= ~f.mkt.map(m.mtype).isin(P["bad_types"])
        f = f[keep]
    pooled = f.pnl_gross.sum() / f.usd.sum()
    out = {}
    for b, g in f.groupby("band", observed=True):
        n = g.event.nunique()
        w = n / (n + 30.0)
        out[str(b)] = w * (g.pnl_gross.sum() / g.usd.sum()) + (1 - w) * pooled
    out["_pooled"] = pooled
    return out


def decide_market(ts, p0, sz, hb0, grid, P):
    """Vectorised ex-ante state at each grid time t0 (prints with ts < t0 only). Returns dict of arrays."""
    n = len(ts)
    hi = np.searchsorted(ts, grid, "left")
    ok = hi > 0
    last = np.where(ok, p0[np.maximum(hi - 1, 0)], np.nan)
    fav = np.where(last >= 0.5, 0, 1)
    # last print on each side of outcome 0's book, before t0
    idx_all = np.arange(n)
    lb = np.maximum.accumulate(np.where(hb0, idx_all, -1)) if n else np.array([], int)      # last bid0-side print index
    la = np.maximum.accumulate(np.where(~hb0, idx_all, -1)) if n else np.array([], int)
    ib = np.where(ok, lb[np.maximum(hi - 1, 0)], -1); ia = np.where(ok, la[np.maximum(hi - 1, 0)], -1)
    bid0 = np.where(ib >= 0, p0[np.maximum(ib, 0)], np.nan); ask0 = np.where(ia >= 0, p0[np.maximum(ia, 0)], np.nan)
    # favorite-token book proxies: token 1's bid = 1 - ask0, ask = 1 - bid0
    bidF = np.where(fav == 0, bid0, 1 - ask0); askF = np.where(fav == 0, ask0, 1 - bid0)
    lo = np.searchsorted(ts, grid - P["stable_h"] * 3600, "left")
    mn = np.full(len(grid), np.nan); mx = np.full(len(grid), np.nan)
    w = hi > lo
    if w.any():
        pad = np.r_[p0, p0[-1]]
        idx = np.empty(2 * int(w.sum()), np.int64); idx[0::2], idx[1::2] = lo[w], hi[w]
        mn[w] = np.minimum.reduceat(pad, idx)[0::2]; mx[w] = np.maximum.reduceat(pad, idx)[0::2]
    loF = np.where(fav == 0, mn, 1 - mx)
    cum = np.r_[0.0, np.cumsum(sz)]
    return dict(fav=fav, last=np.where(fav == 0, last, 1 - last), bidF=bidF, askF=askF, loF=loF, cumvol=cum[hi], hi=hi)


def fills_after(ts, p0, sz, hb0, fav, t0, t1, limit, passive, touch):
    """(shares_available, vwap, first_fill_ts) from prints with t0 < ts <= t1 on the relevant side of the favorite."""
    a = np.searchsorted(ts, t0, "right"); b = np.searchsorted(ts, t1, "right")
    if b <= a:
        return 0.0, np.nan, 0
    pF = p0[a:b] if fav == 0 else 1 - p0[a:b]
    bid_side = hb0[a:b] if fav == 0 else ~hb0[a:b]             # print took liquidity from the favorite's BID side
    s = sz[a:b]; tt = ts[a:b]
    if passive:
        thr = bid_side & (pF < limit - 5e-5)                   # strictly through our bid
        at = bid_side & (np.abs(pF - limit) <= 5e-5)
        wgt = thr * 1.0 + at * touch
        v = float((s * wgt).sum())
        if v <= 0:
            return 0.0, np.nan, 0
        return v, float(limit), int(tt[wgt > 0][0])            # passive fills at our own price
    okp = (~bid_side) & (pF <= limit + 5e-5)                   # favorite-ask side at or below our marketable limit
    v = float(s[okp].sum())
    if v <= 0:
        return 0.0, np.nan, 0
    return v, float((pF[okp] * s[okp]).sum() / v), int(tt[okp][0])


def simulate(params: dict | None = None) -> pd.DataFrame:
    P = {**DEFAULTS, **(params or {})}
    d = load(); m = d["m"]; tape = d["tape"]
    edge = P.get("edge_table") or edge_table(P)
    lagt = P.get("lag_table") or lag_table(m)
    cand = []
    for k, (ts, p0, sz, hb0) in tape.items():
        r = m.loc[k]
        if not np.isfinite(r.sched_ts) or len(ts) < 2:
            continue
        if P["use_filter"] and (r.category in P["bad_cats"] or r.mtype in P["bad_types"]):
            continue
        g0 = (int(ts[0]) // DAY + 1) * DAY
        g1 = int(min(r.sched_ts - P["min_tts_h"] * 3600, r.closed_time_ts - 1))      # a closed market is not tradable
        if g1 < g0:
            continue
        grid = np.arange(g0, g1 + 1, DAY, dtype=np.int64)
        s = decide_market(ts, p0, sz, hb0, grid, P)
        tts_h = (r.sched_ts - grid) / 3600
        passive = P["mode"] == "passive"
        tick = tick_of(s["askF"])
        px = np.fmin(s["bidF"] + tick, s["askF"] - tick) if passive else s["askF"]
        px = np.round(px / tick) * tick
        ok = np.isfinite(px) & np.isfinite(s["bidF"]) & np.isfinite(s["askF"]) & (s["askF"] >= s["bidF"]) & (px >= P["lo"] - 1e-9) & (px <= P["hi"] + 1e-9)
        if P["use_filter"]:
            ok &= (s["loF"] >= P["stable_px"]) & (s["cumvol"] >= P["min_cumvol"])
        if P["max_tts_h"]:
            ok &= tts_h <= P["max_tts_h"]
        if not ok.any():
            continue
        fee_rate = float(r.fee_rate) if np.isfinite(r.fee_rate) else 0.0
        fee = 0.0 if passive else fee_rate * px * (1 - px)
        e = np.array([edge.get(str(b), edge["_pooled"]) for b in band_of(np.where(ok, px, 0.9))])
        p_hat = np.clip(px * (1 + e), 0, 0.9995)
        exp_roi = (p_hat - px - fee) / (px + fee)
        exp_lock = np.maximum(tts_h / 24 + lagt.get(r.category, 1.0), 1.0)           # ex-ante expected lock (days)
        ok &= (exp_roi * 365 / exp_lock >= P["hurdle"]) & (p_hat > px + fee)
        for j in np.flatnonzero(ok):
            cand.append((int(grid[j]), k, int(s["fav"][j]), float(px[j]), float(fee if np.isscalar(fee) else fee[j]),
                         float(p_hat[j]), float(tts_h[j]), float(exp_roi[j] * 365 / exp_lock[j]), float(s["askF"][j]), float(s["bidF"][j])))
    cand.sort()
    B = P["bankroll"]
    ev_open, cl_open, heap, open_tot = {}, {}, [], 0.0
    rows = []
    passive = P["mode"] == "passive"
    for (t0, k, fav, px, fee, p_hat, tts_h, y_hat, askF, bidF) in cand:
        r = m.loc[k]
        while heap and heap[0][0] <= t0:
            _, c, e_, cl_ = heapq.heappop(heap)
            open_tot -= c; ev_open[e_] -= c; cl_open[cl_] -= c
        cl = (int(r.sched_ts // WEEK), r.category)
        kelly = P["lam"] * (p_hat - px - fee) / max(1 - px - fee, 1e-6)
        f = min(kelly, P["cap_order"], P["cap_event"] - ev_open.get(r.event, 0.0) / B, P["cap_cluster"] - cl_open.get(cl, 0.0) / B,
                P["cap_open"] - open_tot / B)
        if f * B < P["min_order_usd"]:
            continue
        ts, p0, sz, hb0 = tape[k]
        tick = float(tick_of(askF))
        limit = px if passive else askF + tick
        t1 = t0 + (P["life_h"] if passive else P["taker_life_h"]) * 3600
        t1 = min(t1, r.closed_time_ts - 1)
        avail, vwap, t_fill = fills_after(ts, p0, sz, hb0, fav, t0, t1, limit, passive, P["touch"])
        want = f * B / (px + fee)
        sh = min(want, P["participation"] * avail)
        if sh * px < P["min_order_usd"]:
            rows.append(dict(mkt=k, t0=t0, filled=False, want_shares=want, shares=0.0, price=px, fav=fav, cost=0.0, y_hat=y_hat, tts_h=tts_h))
            continue
        fee_x = 0.0 if passive else float(r.fee_rate if np.isfinite(r.fee_rate) else 0.0) * vwap * (1 - vwap)
        cost = sh * (vwap + fee_x)
        won = int(fav == r.winner_index)
        open_tot += cost; ev_open[r.event] = ev_open.get(r.event, 0.0) + cost; cl_open[cl] = cl_open.get(cl, 0.0) + cost
        heapq.heappush(heap, (int(r.closed_time_ts), cost, r.event, cl))
        rows.append(dict(mkt=k, t0=t0, filled=True, want_shares=want, shares=sh, price=vwap, fav=fav, cost=cost, fee=sh * fee_x,
                         won=won, pnl=sh * won - cost, t_fill=t_fill, y_hat=y_hat, tts_h=tts_h, p_hat=p_hat, limit=limit))
    out = pd.DataFrame(rows)
    if not len(out):
        return out
    mm = m.loc[out.mkt]
    for c in ("event", "category", "mtype", "neg_risk", "closed_time_ts", "end_date_ts", "sched_ts", "fee_rate", "weight", "question"):
        out[c] = mm[c].to_numpy()
    out["mode"] = P["mode"]
    fl = out.filled.to_numpy(bool)
    lock, pre, lag = lock_split(out.t_fill.where(fl, out.t0), out.end_date_ts, out.closed_time_ts)
    out["lock_d"], out["pre_d"], out["lag_d"] = lock, pre, lag
    out["capd"] = out.cost * out.lock_d
    out["week"] = (out.closed_time_ts // WEEK).astype(int)
    out["period"] = np.where(out.t0 < SPLIT, "train", "test")
    out["f"] = out.cost / B
    out["bankroll"] = B
    return out


def summarize(df: pd.DataFrame, draws: int = 2000) -> dict:
    sent = len(df)
    f = df[df.filled] if sent else df
    if not len(f):
        return dict(orders=sent, n=0)
    cells = f.groupby(["event", "week"], sort=False)[["pnl", "cost", "capd"]].sum().reset_index()
    lo, hi, pp = twoway_boot(cells, "pnl", "cost", draws)
    ylo, yhi, _ = twoway_boot(cells, "pnl", "capd", draws, scale=365.0)
    B = float(f.bankroll.iloc[0])
    span_d = max((f.closed_time_ts.max() - f.t0.min()) / DAY, 1.0)
    # equity curve marked at resolution
    eq = f.sort_values("closed_time_ts").pnl.cumsum().to_numpy()
    peak = np.maximum.accumulate(np.r_[0.0, eq])[1:]
    ev = f.groupby("event").pnl.sum().sort_values(ascending=False)
    ex3 = f[~f.event.isin(ev.index[:3])]
    sh = f.shares.sum()
    return dict(orders=sent, n=len(f), fill_rate_orders=len(f) / sent, fill_rate_shares=sh / df.want_shares.sum(),
                n_markets=f.mkt.nunique(), n_events=f.event.nunique(), n_weeks=f.week.nunique(), cost=f.cost.sum(), pnl=f.pnl.sum(),
                avg_price=(f.price * f.shares).sum() / sh, hit_rate=(f.shares * f.won).sum() / sh,
                hit_edge_pp=100 * ((f.shares * f.won).sum() / sh - f.cost.sum() / sh),
                n_losing_markets=int(f.mkt[f.won == 0].nunique()), roi_net=f.pnl.sum() / f.cost.sum(), roi_lo=lo, roi_hi=hi, p_roi_pos=pp,
                lock_days=f.capd.sum() / f.cost.sum(), pre_end_days=(f.cost * f.pre_d).sum() / f.cost.sum(),
                settle_lag_days=(f.cost * f.lag_d).sum() / f.cost.sum(),
                yield_ann_locked=365 * f.pnl.sum() / f.capd.sum(), yield_lo=ylo, yield_hi=yhi,
                bankroll_return_ann=f.pnl.sum() / B * 365 / span_d, avg_utilization=f.capd.sum() / (B * span_d),
                max_drawdown_pct_bankroll=100 * float((peak - eq).max()) / B, span_days=span_d,
                roi_ex_top3_events_DIAGNOSTIC=ex3.pnl.sum() / ex3.cost.sum() if len(ex3) else np.nan)


VARIANTS = {
    "A1_base_passive": dict(mode="passive"),
    "A1_base_taker": dict(mode="taker"),
    "A1_passive_touch50": dict(mode="passive", touch=0.5),
    "A1_passive_excl_types": dict(mode="passive", bad_types=("price_path", "measured_count")),
    "A1_passive_tts<=30d": dict(mode="passive", max_tts_h=720.0),
    "A1_passive_tts<=7d": dict(mode="passive", max_tts_h=168.0),
    "A1_taker_tts<=30d": dict(mode="taker", max_tts_h=720.0),
    "A1_taker_tts<=7d": dict(mode="taker", max_tts_h=168.0),
    "A1_passive_px<=0.98": dict(mode="passive", hi=0.98),
    "A1_passive_no_hurdle": dict(mode="passive", hurdle=-9.0),
    "A0_unfiltered_passive": dict(mode="passive", use_filter=False, hurdle=-9.0, bad_cats=()),
    "A0_unfiltered_taker": dict(mode="taker", use_filter=False, hurdle=-9.0, bad_cats=()),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    os.makedirs(f"{OUT}/phase5", exist_ok=True)
    rows = []
    for name, p in VARIANTS.items():
        if a.only and name not in a.only.split(","):
            continue
        df = simulate(p)
        df.to_parquet(f"{OUT}/phase5/a1_positions_{name.replace('<=', 'le')}.parquet")
        for period in ("all", "train", "test"):
            g = df if period == "all" else df[df.period == period]
            rows.append(dict(variant=name, period=period, **summarize(g, a.draws)))
        print(name, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in rows[-1].items() if k in ("n", "n_events", "cost", "roi_net", "roi_lo", "roi_hi", "yield_ann_locked", "bankroll_return_ann", "fill_rate_shares")}, flush=True)
    out = pd.DataFrame(rows)
    path = f"{OUT}/phase5/a1_summary.csv"
    if a.only and os.path.exists(path):
        old = pd.read_csv(path)
        out = pd.concat([old[~old.variant.isin(out.variant)], out])
    out.to_csv(path, index=False, float_format="%.6g")
    e = edge_table(DEFAULTS); pd.Series(e).to_csv(f"{OUT}/phase5/a1_edge_table_train.csv", header=["edge_hat"])
    pd.Series(lag_table(load()["m"])).to_csv(f"{OUT}/phase5/a1_lag_table_train.csv", header=["median_settle_lag_days"])
    pd.set_option("display.width", 250)
    print(out[["variant", "period", "orders", "n", "fill_rate_shares", "n_events", "cost", "avg_price", "hit_rate", "n_losing_markets", "roi_net", "roi_lo", "roi_hi",
               "p_roi_pos", "lock_days", "settle_lag_days", "yield_ann_locked", "yield_lo", "yield_hi", "bankroll_return_ann", "avg_utilization", "max_drawdown_pct_bankroll"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
