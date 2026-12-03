"""E2 step 5: point-in-time decision-snapshot panel (market x side x 12h grid) + resolution validation.

python -m longshot.crypto.build --out /srv/longshot-data/e2

For every in-scope market, both sides (YES / NO treated symmetrically) and every 00:00/12:00 UTC grid time
t with 0 < scheduled endDate - t <= 28d (horizon measured ONLY against scheduled endDate):
  market state from the taker tape strictly BEFORE t (bid/ask estimates, cumulative share volume),
  fair values from B1/B2/B3 using reference data strictly BEFORE t,
  forward tape statistics over (t, t+12h] used only by the execution simulator (fills), never by gates.

Trade tape -> side space. The taker feed has exactly one row per transaction (verified: 0 duplicate
tx hashes; makers appear only in the full feed, either as the same token/opposite side or as the
COMPLEMENT token/same side when the exchange mints/merges). A taker BUY of NO at q is therefore a
hit on the YES bid at 1-q, and a taker SELL of NO at q lifts the YES ask at 1-q. Mapping every taker
row into the side's own price space counts both kinds of fills exactly once.
"""
from __future__ import annotations

import argparse
import os

import numpy as np
import pandas as pd

from . import models
from .refdata import load_klines

GRID = 12 * 3600
LOOKBACK = 24 * 3600
MAX_H = 28 * 86400
DAY = 86400


class Ref:
    """Per-asset reference series + point-in-time vol forecasts."""

    def __init__(self, out: str, sym: str):
        k = load_klines(out, sym)
        self.ok = len(k) > 1000
        if not self.ok:
            return
        self.ts = k.ts.to_numpy(np.int64)
        self.high, self.low, self.close = (k[c].to_numpy(float) for c in ("high", "low", "close"))
        # 5-minute log returns -> daily realised variance per completed UTC day
        k5 = k[k.ts % 300 == 240]  # candle opening at :04/:09.. closes on the 5m boundary
        lr = np.diff(np.log(k5.close.to_numpy(float)))
        d = (k5.ts.to_numpy(np.int64)[1:] + 60) // DAY
        rv = pd.Series(lr * lr).groupby(d).sum()
        cnt = pd.Series(lr).groupby(d).size()
        rv = rv[cnt >= 250]  # complete-ish days only
        self.day0 = int(rv.index.min())
        full = rv.reindex(range(self.day0, int(rv.index.max()) + 1)).ffill()
        self.rv = full.to_numpy(float)
        self.har = models.har_forecast(self.rv)
        cs = np.concatenate([[0.0], np.cumsum(self.rv)])
        n = len(self.rv)
        idx = np.arange(n)
        self.rv30 = (cs[idx + 1] - cs[np.maximum(idx - 29, 0)]) / (idx + 1 - np.maximum(idx - 29, 0))
        self.rv7 = (cs[idx + 1] - cs[np.maximum(idx - 6, 0)]) / (idx + 1 - np.maximum(idx - 6, 0))
        fwd = np.full(n, np.nan)
        v = idx + 30 < n
        fwd[v] = (cs[idx[v] + 31] - cs[idx[v] + 1]) / 30
        self.rv_fwd30 = fwd  # realised over days i+1..i+30 (known only from day i+30)

    def day_idx(self, t):
        """Index of the last COMPLETED UTC day strictly before t."""
        return np.clip(np.asarray(t, np.int64) // DAY - 1 - self.day0, 0, len(self.rv) - 1)

    def spot(self, t):
        """Close of the last 1m candle that closed at or before t."""
        i = np.searchsorted(self.ts, np.asarray(t, np.int64) - 60, side="right") - 1
        return self.close[np.clip(i, 0, len(self.close) - 1)]

    def har_var_h(self, t, horizon_days):
        """Forecast per-HOUR variance over the horizon, made with data through the last completed day."""
        return models.interp_horizon(self.har, self.day_idx(t), horizon_days) / 24.0


def noon_et(end_ts: int) -> int:
    from datetime import datetime
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    d = datetime.fromtimestamp(end_ts, et)
    return int(d.replace(hour=12, minute=0, second=0, microsecond=0).timestamp())


def load_dvol(out: str, cur: str):
    d = pd.read_parquet(os.path.join(out, "ref", f"dvol_{cur}.parquet"))
    return d.ts.to_numpy(np.int64), d.close.to_numpy(float)


def dvol_at(dv, t):
    """Last hourly DVOL close whose bar ended at or before t (bar ts = bar open)."""
    ts, c = dv
    i = np.searchsorted(ts, np.asarray(t, np.int64) - 3600, side="right") - 1
    return np.where(i >= 0, c[np.clip(i, 0, len(c) - 1)], np.nan) / 100.0


def vrp_ratio(ref: Ref, dv, t, fallback=0.85, min_obs=45):
    """Point-in-time expanding median of realised/implied vol: sqrt(RV_fwd30 * 365) / DVOL observed at
    the start of each 30d window, using only windows fully realised before t."""
    days = np.arange(len(ref.rv))
    iv = dvol_at(dv, (days + ref.day0 + 1) * DAY)
    ratio = np.sqrt(ref.rv_fwd30 * 365.0) / iv
    out = np.full(len(np.atleast_1d(t)), fallback)
    di = np.atleast_1d(ref.day_idx(t))
    for k, i in enumerate(di):
        r = ratio[: max(i - 30, 0)]
        r = r[np.isfinite(r)]
        if len(r) >= min_obs:
            out[k] = float(np.median(r))
    return out


def tape_side(tr: pd.DataFrame, side: int):
    """Taker tape in the price space of `side` (0=YES token, 1=NO token).
    Returns ts, px, sz, is_buy (taker lifts this side's ask) arrays sorted by ts."""
    oi = tr.oi.to_numpy()
    px = tr.price.to_numpy(float)
    buy = tr.buy.to_numpy(bool)
    same = oi == side
    return tr.ts.to_numpy(np.int64), np.where(same, px, 1.0 - px), tr["size"].to_numpy(float), np.where(same, buy, ~buy)


def last_before(ts_ev, px_ev, grid, lookback):
    """Price of the last event strictly before each grid time (NaN if none within lookback)."""
    if len(ts_ev) == 0:
        return np.full(len(grid), np.nan)
    i = np.searchsorted(ts_ev, grid, side="left") - 1
    ok = (i >= 0) & (grid - ts_ev[np.clip(i, 0, None)] <= lookback)
    return np.where(ok, px_ev[np.clip(i, 0, None)], np.nan)


def window_stats(ts_ev, px_ev, sz_ev, grid, width):
    """min px, max px, total size, first px of events in (t, t+width] per grid time."""
    n = len(grid)
    mn, mx, sz, first = (np.full(n, np.nan) for _ in range(4))
    sz[:] = 0.0
    if len(ts_ev) == 0:
        return mn, mx, sz, first
    lo = np.searchsorted(ts_ev, grid, side="right")
    hi = np.searchsorted(ts_ev, grid + width, side="right")
    cs = np.concatenate([[0.0], np.cumsum(sz_ev)])
    sz = cs[hi] - cs[lo]
    for k in np.nonzero(hi > lo)[0]:
        seg = px_ev[lo[k]:hi[k]]
        mn[k], mx[k], first[k] = seg.min(), seg.max(), seg[0]
    return mn, mx, sz, first


def build(out: str, limit: int | None = None):
    u = pd.read_parquet(os.path.join(out, "universe.parquet"))
    if limit:
        u = u.sample(limit, random_state=1)
    refs = {s: Ref(out, s) for s in sorted(u.pair.unique())}
    dv = {c: load_dvol(out, c) for c in ("BTC", "ETH")}
    tt = models.TTable(nu=4.0)
    rows, val = [], []
    for sym, g in u.groupby("pair"):
        ref = refs[sym]
        if not ref.ok:
            val.extend(dict(market_id=m, pair=sym, status="no_reference_data") for m in g.market_id)
            continue
        asset = g.asset.iloc[0]
        dv_own = dv.get(asset)
        dv_base = dv_own or dv["ETH"]
        base_ref = ref if dv_own else refs.get("ETHUSDT") or Ref(out, "ETHUSDT")
        if not base_ref.ok:
            val.extend(dict(market_id=m, pair=sym, status="no_reference_data") for m in g.market_id)
            continue
        for m in g.itertuples():
            K, direc, touch = float(m.strike), int(m.direction), m.payoff == "TOUCH"
            end, ws = int(m.end_ts), int(m.win_start_ts if touch else m.start_ts)
            # ---- resolution replication (validation only; PnL always uses Polymarket's own outcome)
            if touch:
                a, b = np.searchsorted(ref.ts, ws, "left"), np.searchsorted(ref.ts, end, "left")
                if b <= a:
                    val.append(dict(market_id=m.market_id, pair=sym, status="no_reference_data"))
                    continue
                run = np.maximum.accumulate(ref.high[a:b]) if direc > 0 else np.minimum.accumulate(ref.low[a:b])
                y_ref_title = float(run[-1] >= K) if direc > 0 else float(run[-1] <= K)
                # effective window: a strike already touched between the title's window start and the
                # market's listing is (empirically) not counted by the resolver -> start at listing
                ws = max(ws, int(m.start_ts))
                a = np.searchsorted(ref.ts, ws, "left")
                if b <= a:
                    val.append(dict(market_id=m.market_id, pair=sym, status="no_reference_data"))
                    continue
                run = np.maximum.accumulate(ref.high[a:b]) if direc > 0 else np.minimum.accumulate(ref.low[a:b])
                y_ref = float(run[-1] >= K) if direc > 0 else float(run[-1] <= K)
                hit = np.nonzero(run >= K if direc > 0 else run <= K)[0]
                touch_ts = int(ref.ts[a + hit[0]]) + 60 if len(hit) else None
            else:
                fix = noon_et(end)  # the 12:00 ET 1m candle of the title date (== scheduled end for the recurring series)
                i = np.searchsorted(ref.ts, fix, "left")
                y_ref_title = np.nan
                if i >= len(ref.ts) or ref.ts[i] != fix:
                    val.append(dict(market_id=m.market_id, pair=sym, status="no_reference_data"))
                    continue
                c = ref.close[i]
                y_ref = float(c > K) if direc > 0 else float(c < K)
                touch_ts = None
            val.append(dict(market_id=m.market_id, pair=sym, payoff=m.payoff, status="ok", y_ref=y_ref, y_ref_title=y_ref_title, y_pm=m.y_yes,
                            volume=m.volume, end_ts=end))
            # ---- grid
            t0 = (int(m.start_ts) // GRID + 1) * GRID
            grid = np.arange(max(t0, end - MAX_H), end, GRID, dtype=np.int64)
            grid = grid[grid >= ws] if touch else grid
            if len(grid) == 0:
                continue
            p = os.path.join(out, "trades", m.condition_id + ".parquet")
            if not os.path.exists(p):
                continue
            tr = pd.read_parquet(p)
            if len(tr) == 0:
                continue
            truncated = bool(tr.truncated.iloc[0])
            # ---- models (YES probability), strictly point-in-time
            S = ref.spot(grid)
            T = (end - grid).astype(float)
            n_h = T / 3600.0
            b = np.log(K / S)
            if touch:
                touched = np.array([touch_ts is not None and touch_ts <= t for t in grid])
            else:
                touched = np.zeros(len(grid), bool)
            pay = np.full(len(grid), m.payoff)
            dr = np.full(len(grid), direc)
            iv = dvol_at(dv_base, grid)
            proxy = dv_own is None
            if proxy:  # alt: scale ETH DVOL by trailing-30d realised vol ratio (alt / ETH), point-in-time
                iv = iv * np.sqrt(ref.rv30[ref.day_idx(grid)] / base_ref.rv30[base_ref.day_idx(grid)])
            p1 = models.prob_yes_gbm(pay, dr, b, iv * np.sqrt(T / models.YEAR))
            var_h = ref.har_var_h(grid, T / DAY)
            p2 = tt.prob_yes(pay, dr, b, np.sqrt(var_h), n_h)
            rho = vrp_ratio(base_ref, dv_base, grid)
            var_iv_h = (iv * rho) ** 2 / (365.0 * 24.0)
            p3 = tt.prob_yes(pay, dr, b, np.sqrt(0.5 * var_iv_h + 0.5 * var_h), n_h)
            for arr in (p1, p2, p3):
                arr[touched] = 1.0
            rv7 = np.sqrt(ref.rv7[ref.day_idx(grid)] * 365.0)
            # ---- tape, both sides
            ts_all = tr.ts.to_numpy(np.int64)
            cum = np.concatenate([[0.0], np.cumsum(tr["size"].to_numpy(float))])
            cum_sz = cum[np.searchsorted(ts_all, grid, side="left")]
            for side in (0, 1):
                ts_, px, sz, isbuy = tape_side(tr, side)
                sb, ss = isbuy, ~isbuy
                bid = last_before(ts_[ss], px[ss], grid, LOOKBACK)
                ask = last_before(ts_[sb], px[sb], grid, LOOKBACK)
                last = last_before(ts_, px, grid, LOOKBACK)
                mn_s, mx_s, sz_s, _ = window_stats(ts_[ss], px[ss], sz[ss], grid, GRID)
                _, mx_b, sz_b, first_b = window_stats(ts_[sb], px[sb], sz[sb], grid, GRID)
                yes = side == 0
                rows.append(pd.DataFrame(dict(
                    market_id=m.market_id, side=np.int8(side), t=grid, end_ts=end, bid_est=bid, ask_est=ask, last_px=last,
                    cum_sz=cum_sz, min_sell_px=mn_s, max_sell_px=mx_s, sell_sz=sz_s, next_buy_px=first_b,
                    max_buy_px=mx_b, buy_sz=sz_b,
                    p_B1=p1 if yes else 1 - p1, p_B2=p2 if yes else 1 - p2, p_B3=p3 if yes else 1 - p3,
                    touched=touched, spot=S, iv=iv, rv7=rv7, b1_proxy=proxy, truncated=truncated,
                    y=m.y_yes if yes else 1.0 - m.y_yes)))
    panel = pd.concat(rows, ignore_index=True)
    two = np.isfinite(panel.bid_est) & np.isfinite(panel.ask_est) & (panel.bid_est < panel.ask_est)
    panel["p_mkt"] = np.where(two, (panel.bid_est + panel.ask_est) / 2, panel.last_px)
    panel["two_sided"] = two
    meta = u.set_index("market_id")[["condition_id", "payoff", "asset", "strike", "direction", "event_id", "series_slug",
                                      "fee_rate", "fee_exp", "tick", "volume", "start_ts"]]
    panel = panel.join(meta, on="market_id")
    wk = pd.to_datetime(panel.end_ts, unit="s").dt.isocalendar()
    panel["week"] = (wk.year.astype(str) + "-W" + wk.week.astype(str).str.zfill(2)).to_numpy()
    panel["event"] = panel.asset + "|" + panel.week
    q = pd.to_datetime(panel.end_ts, unit="s").dt.to_period("Q").astype(str)
    panel["quarter"] = q.to_numpy()
    panel["horizon_d"] = (panel.end_ts - panel.t) / DAY
    # position direction: does the token held win when the asset goes UP?
    up = (panel.direction > 0) == (panel.side == 0)
    panel["pos_dir"] = np.where(up, "up", "down")
    panel = panel.sort_values(["market_id", "side", "t"], kind="stable").reset_index(drop=True)
    return panel, pd.DataFrame(val)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/srv/longshot-data/e2")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    panel, val = build(a.out, a.limit)
    panel.to_parquet(os.path.join(a.out, f"panel{a.tag}.parquet"), compression="zstd")
    val.to_parquet(os.path.join(a.out, f"validation{a.tag}.parquet"))
    cand = panel[(panel.horizon_d >= 1) & (panel.horizon_d <= 28) & (panel.p_mkt >= 0.02) & (panel.p_mkt <= 0.25)
                 & ~panel.touched]
    cand.to_parquet(os.path.join(a.out, f"candidates{a.tag}.parquet"), compression="zstd")
    ok = val[val.status == "ok"]
    print("panel", panel.shape, "candidates", cand.shape, "markets", panel.market_id.nunique())
    print("validation status", val.status.value_counts().to_dict())
    if len(ok):
        print("resolution agreement", float((ok.y_ref == ok.y_pm).mean()),
              ok.assign(agree=ok.y_ref == ok.y_pm).groupby("payoff").agree.agg(["mean", "size"]).to_dict())


if __name__ == "__main__":
    main()
