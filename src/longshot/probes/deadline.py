"""E4b — Sleeve C2 pre-deadline capitulation probe: historical tape replay (shadow bids only).

Thesis under test (spec §3.3 C2): passive resting bids at 3c-15c, posted strictly 6h-24h BEFORE the
scheduled endDate (zero post-endDate fills), on binary markets where one side dropped > 25% in 24h.

Hygiene: the only clock is the ex-ante scheduled endDate T. A market must still be open at the decision
time tau (knowable at tau); nothing else about its realized close is used. All cutoffs are identical for
winners and losers. Fills come only from taker prints that would have crossed a resting bid.
"""
from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import pandas as pd

from .. import poly
from ..http import get_json

CATS = ["politics", "elections", "geopolitics", "culture", "tech", "finance_econ", "other"]
H = 3600
DECISION_LEADS_H = (24, 18, 12)   # tau = T - lead; first trigger wins (one entry per market-side)
DROP = 0.25                        # side price fell by more than 25% over the trailing 24h
BAND = (0.03, 0.15)                # resting-bid band
BID_RULES = {"near_0.90": 0.90, "mid_0.75": 0.75, "deep_0.50": 0.50}  # bid = floor_cent(rule * p_side(tau))
CLIP_USD = 25.0


def candidates(markets_path: str, start="2025-10-01", end="2026-12-01") -> pd.DataFrame:
    m = pd.read_parquet(markets_path)
    T = m.end_date_ts
    keep = (m.clean_binary & ~m.neg_risk & ~m.event_neg_risk & m.category.isin(CATS)
            & ~m.tags.fillna("").str.contains("recurring|up-or-down")
            & (m.closed_time_ts > T - 24 * H)          # still open at the first decision time (ex-ante knowable)
            & (m.start_date_ts < T - 72 * H)            # market at least 3 days old at T
            & (T >= pd.Timestamp(start, tz="UTC").timestamp()) & (T < pd.Timestamp(end, tz="UTC").timestamp()))
    c = m[keep].copy()
    c["token_yes"] = c.token_ids.map(lambda x: poly.jl(x)[0])
    c["token_no"] = c.token_ids.map(lambda x: poly.jl(x)[1])
    return c.drop_duplicates("condition_id").reset_index(drop=True)


def prices_from_trades(trades: pd.DataFrame, c: pd.DataFrame) -> pd.DataFrame:
    """YES-equivalent last-trade price series per market from taker prints (price of NO prints -> 1 - price).

    The Data API keeps 10-minute price buckets for only ~75 days, so the permanent trade tape is the one
    price source that is consistent across the whole replay span.
    """
    yes = dict(zip(c.condition_id, c.token_yes))
    t = trades[["condition_id", "timestamp", "price", "token_id"]].copy()
    is_yes = t.token_id.to_numpy() == t.condition_id.map(yes).to_numpy()
    t["price"] = np.where(is_yes, t.price, 1 - t.price)
    return t[["condition_id", "timestamp", "price"]].sort_values(["condition_id", "timestamp"])


def _asof(ts: np.ndarray, px: np.ndarray, t: float, max_stale: float) -> float:
    i = np.searchsorted(ts, t, side="right") - 1
    if i < 0 or t - ts[i] > max_stale:
        return np.nan
    return float(px[i])


def find_entries(c: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    """One row per market-side that is in band at some decision time; `triggered` marks the >25% 24h drop.

    Control rows (in band at T-24h, not triggered at any decision time) keep tau = T-24h.
    """
    rows = []
    by = {k: (g.timestamp.to_numpy(), g.price.to_numpy()) for k, g in prices.sort_values("timestamp").groupby("condition_id")}
    for r in c.itertuples():
        if r.condition_id not in by:
            continue
        ts, px = by[r.condition_id]
        T = r.end_date_ts
        for side in (0, 1):
            ent = None
            for lead in DECISION_LEADS_H:
                tau = T - lead * H
                if r.closed_time_ts <= tau:        # already closed at tau -> not tradable (knowable at tau)
                    continue
                p_now, p_prev = _asof(ts, px, tau, 6 * H), _asof(ts, px, tau - 24 * H, 12 * H)
                if np.isnan(p_now) or np.isnan(p_prev):
                    continue
                if side == 1:
                    p_now, p_prev = 1 - p_now, 1 - p_prev
                trig = p_prev > 0 and p_now <= (1 - DROP) * p_prev
                if trig:
                    ent = dict(tau=tau, lead_h=lead, p_tau=p_now, p_prev=p_prev, triggered=True)
                    break
                if ent is None and lead == DECISION_LEADS_H[0]:
                    ent = dict(tau=tau, lead_h=lead, p_tau=p_now, p_prev=p_prev, triggered=False)
            if ent is None or not (0.03 <= ent["p_tau"] <= 0.20):
                continue
            rows.append(dict(condition_id=r.condition_id, side=side, token=r.token_yes if side == 0 else r.token_no,
                             comp_token=r.token_no if side == 0 else r.token_yes, T=T, won=int(r.winner_index == side),
                             event=str(r.event_id), category=r.category, volume=r.volume, question=r.question, **ent))
    return pd.DataFrame(rows)


TCOLS = ["side", "token_id", "size", "price", "timestamp", "transaction_hash"]


def _pull_trades(cid: str, t0: int, t1: int) -> pd.DataFrame:
    fr = []
    for rows, _ in poly.data_walk("/trades", {"condition": cid, "limit": 1000, "taker_only": "true",
                                              "start": t0, "end": t1}, 200):
        if rows:
            fr.append(pd.DataFrame(rows)[TCOLS])
    d = pd.concat(fr, ignore_index=True) if fr else pd.DataFrame(columns=TCOLS)
    d["condition_id"] = cid
    return d


def pull_trades(c: pd.DataFrame, out_dir: str, workers: int = 4, shard: int = 300):
    """Taker prints in [T-50h, T] for every candidate market (taker feed: one row per taker execution)."""
    os.makedirs(out_dir, exist_ok=True)
    mk = c.drop_duplicates("condition_id")[["condition_id", "end_date_ts"]].rename(columns={"end_date_ts": "T"}).reset_index(drop=True)
    for i in range(0, len(mk), shard):
        path = os.path.join(out_dir, f"trades_{i:06d}.parquet")
        if os.path.exists(path):
            continue
        frames, errs = [], 0
        with ThreadPoolExecutor(workers) as ex:
            futs = [ex.submit(_pull_trades, r.condition_id, int(r.T - 50 * H), int(r.T))
                    for r in mk.iloc[i:i + shard].itertuples()]
            for f in as_completed(futs):
                try:
                    frames.append(f.result())
                except Exception as e:  # noqa: BLE001
                    errs += 1
                    print("ERR trades", repr(e)[:160], flush=True)
        pd.concat(frames, ignore_index=True).to_parquet(path + ".tmp")
        os.replace(path + ".tmp", path)
        print(f"trades shard {i} done errs={errs}", flush=True)


def simulate(entries: pd.DataFrame, trades: pd.DataFrame, cancel_lead_h: float = 6.0, fill: str = "through",
             clip_usd: float = CLIP_USD) -> pd.DataFrame:
    """Shadow resting bids. A bid of token X at b (resting tau -> T - cancel_lead_h) is hit by taker flow:
        taker SELL X at price <= b   or   taker BUY complement at price >= 1 - b
    `through`: only prints strictly through the bid count (conservative: we are last in queue at b).
    `touch`  : prints at-or-through count (optimistic: front of queue).
    Filled shares = min(clip shares, eligible taker volume). Maker fee = 0. Hold to resolution.
    """
    tr = {k: g for k, g in trades.groupby("condition_id")}
    out = []
    for e in entries.itertuples():
        g = tr.get(e.condition_id)
        t_cancel = e.T - cancel_lead_h * H
        for rule, mult in BID_RULES.items():
            b = np.floor(mult * e.p_tau * 100 + 1e-9) / 100
            if not (BAND[0] <= b <= BAND[1]):
                continue
            vol, t_fill = 0.0, np.nan
            if g is not None and len(g):
                w = g[(g.timestamp > e.tau) & (g.timestamp <= t_cancel)]
                own = w[(w.token_id == e.token) & (w.side == "SELL")]
                comp = w[(w.token_id == e.comp_token) & (w.side == "BUY")]
                eps = 1e-9
                if fill == "through":
                    ho, hc = own[own.price < b - eps], comp[comp.price > 1 - b + eps]
                else:
                    ho, hc = own[own.price <= b + eps], comp[comp.price >= 1 - b - eps]
                vol = ho["size"].sum() + hc["size"].sum()
                if vol > 0:
                    t_fill = float(min(ho.timestamp.min() if len(ho) else np.inf, hc.timestamp.min() if len(hc) else np.inf))
            shares = clip_usd / b
            filled = min(shares, float(vol))
            cost = filled * b
            pnl = filled * (1 - b) if e.won else -cost
            out.append(dict(condition_id=e.condition_id, side=e.side, event=e.event, category=e.category, T=e.T,
                            tau=e.tau, lead_h=e.lead_h, triggered=e.triggered, p_tau=e.p_tau, p_prev=e.p_prev,
                            rule=rule, price=b, won=e.won, filled=filled > 0, ts_entry=t_fill, end_ts=e.T,
                            clv_key=f"{e.condition_id}|{e.side}", fill_frac=filled / shares,
                            cost=cost, pnl=pnl, cancel_lead_h=cancel_lead_h, fill=fill))
    d = pd.DataFrame(out)
    if len(d):
        wk = pd.to_datetime(d["T"], unit="s", utc=True)
        d["week"] = wk.dt.strftime("%G-W%V")
        d["tcluster"] = d["week"]
        d["month"] = wk.dt.strftime("%Y-%m")
        d["period"] = np.where(wk < pd.Timestamp("2026-04-01", tz="UTC"), "pre_2026-04", "post_2026-04")
    return d


def side_prints(trades: pd.DataFrame, c: pd.DataFrame) -> dict:
    """{ "condition|side": (ts, px) } last-print series in each side's own price terms (for tape-CLV proxy)."""
    p = prices_from_trades(trades, c)
    out = {}
    for cid, g in p.groupby("condition_id"):
        ts, px = g.timestamp.to_numpy(float), g.price.to_numpy(float)
        out[f"{cid}|0"], out[f"{cid}|1"] = (ts, px), (ts, 1 - px)
    return out
