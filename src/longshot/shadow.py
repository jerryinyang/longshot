"""Queue-position-aware shadow execution on RECORDED books + the backfilled trade tape (blueprint §1, E3).

Shadow orders are hypothetical resting bids; nothing is ever sent anywhere. For each order we measure
  * queue-aware fill (time/price priority, conservative: nobody ahead of us ever cancels),
  * adverse selection (outcome / forward mid of filled vs unfilled orders),
  * 1h / 6h / 24h CLV = forward mid minus fill price.

Fill model for a BUY of token X at price b placed at t0 with size q (shares), cancelled at t1:
  queue_ahead = size resting at level b in the last recorded book at/before t0 (0 if we improve the bid)
  taker prints in (t0, t1] that can hit X bids:  SELL X at price p   or   BUY complement at 1-p
     p <  b : level b was swept -> our remaining size fills (at b)
     p == b : consumes queue_ahead first, then us
     p >  b : does not reach us
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import poly

EPS = 1e-9
CLV_HORIZONS_H = (1, 6, 24)


def level_size(levels: list, price: float) -> float:
    for p, s in levels or []:
        if abs(p - price) < EPS:
            return float(s)
    return 0.0


def fill_order(b: float, size: float, queue_ahead: float, prints: pd.DataFrame) -> dict:
    """prints: rows (timestamp, px_x, size) of taker flow able to hit bids of X, already restricted to
    (t0, t1] and sorted by time; px_x is the X-equivalent execution price. Returns fill size / time."""
    remaining, queue, t_first, t_last = size, queue_ahead, None, None
    for ts, px, sz in zip(prints["timestamp"].to_numpy(), prints["px_x"].to_numpy(), prints["size"].to_numpy()):
        if px > b + EPS or remaining <= EPS:
            continue
        if px < b - EPS:
            take = remaining            # the whole level was swept
        else:
            ahead = min(queue, sz)
            queue -= ahead
            take = min(remaining, sz - ahead)
        if take > EPS:
            remaining -= take
            t_first = ts if t_first is None else t_first
            t_last = ts
    filled = size - remaining
    return dict(filled=filled, fill_frac=filled / size if size > 0 else 0.0, t_fill=t_first, t_fill_last=t_last)


def x_equivalent_prints(trades: pd.DataFrame, token: str, comp_token: str) -> pd.DataFrame:
    """Taker prints that can hit resting BUY orders of `token`: SELL token @p, or BUY complement @(1-p)."""
    own = trades[(trades.token_id == token) & (trades.side == "SELL")]
    comp = trades[(trades.token_id == comp_token) & (trades.side == "BUY")]
    d = pd.concat([own.assign(px_x=own.price), comp.assign(px_x=1 - comp.price)], ignore_index=True)
    return d.sort_values("timestamp")[["timestamp", "px_x", "size"]]


def pull_taker_trades(condition_ids: list[str], t0: int, t1: int, max_pages: int = 200) -> pd.DataFrame:
    """Backfill the permanent taker tape for a set of markets over [t0, t1] (seconds)."""
    cols = ["condition_id", "token_id", "side", "price", "size", "timestamp", "transaction_hash"]
    fr = []
    for cid in condition_ids:
        for rows, _ in poly.data_walk("/trades", {"condition": cid, "limit": 1000, "taker_only": "true",
                                                  "start": int(t0), "end": int(t1)}, max_pages):
            if rows:
                fr.append(pd.DataFrame(rows)[cols])
    return pd.concat(fr, ignore_index=True) if fr else pd.DataFrame(columns=cols)


def asof_mid(mids: pd.DataFrame, t_ms: float, max_stale_ms: float = 30 * 60 * 1000) -> float:
    """mids: one token's snapshots sorted by t (ms) with column mid."""
    ts = mids["t"].to_numpy()
    i = np.searchsorted(ts, t_ms, side="right") - 1
    if i < 0 or t_ms - ts[i] > max_stale_ms:
        return np.nan
    return float(mids["mid"].to_numpy()[i])


def evaluate(orders: pd.DataFrame, books: dict, trades: pd.DataFrame, snaps: pd.DataFrame) -> pd.DataFrame:
    """Evaluate shadow orders.

    orders: order_id, token, comp_token, condition_id, t_place (s), t_cancel (s), price, size (shares)
    books : {token: [(t_ms, bids_levels)] sorted} raw recorded bid levels (best-first [[px, size], ...])
    trades: taker tape for the orders' markets
    snaps : recorder snapshots (t ms, token, mid) for forward mids / CLV
    """
    by_cid = {k: g for k, g in trades.groupby("condition_id")}
    by_tok = {k: g.sort_values("t") for k, g in snaps.dropna(subset=["mid"]).groupby("token")}
    out = []
    for o in orders.itertuples():
        hist = books.get(o.token) or []
        q_ahead = 0.0
        for t_ms, bids in hist:
            if t_ms > o.t_place * 1000:
                break
            q_ahead = level_size(bids, o.price)
        tr = by_cid.get(o.condition_id)
        if tr is None or tr.empty:
            pr = pd.DataFrame(columns=["timestamp", "px_x", "size"])
        else:
            pr = x_equivalent_prints(tr, o.token, o.comp_token)
            pr = pr[(pr.timestamp > o.t_place) & (pr.timestamp <= o.t_cancel)]
        f = fill_order(o.price, o.size, q_ahead, pr)
        row = dict(order_id=o.order_id, queue_ahead=q_ahead, **f)
        mids = by_tok.get(o.token)
        ref_t = f["t_fill"] if f["t_fill"] is not None else o.t_place   # unfilled: forward mid from placement
        for h in CLV_HORIZONS_H:
            m = asof_mid(mids, (ref_t + h * 3600) * 1000) if mids is not None else np.nan
            row[f"mid_{h}h"] = m
            row[f"clv_{h}h"] = m - o.price if not np.isnan(m) else np.nan
        out.append(row)
    return orders.merge(pd.DataFrame(out), on="order_id", how="left")


def adverse_selection(ev: pd.DataFrame) -> pd.DataFrame:
    """Filled vs unfilled comparison (forward-mid move from the order price; outcome if `won` present)."""
    ev = ev.assign(is_filled=ev.fill_frac > 0)
    agg = {f"clv_{h}h": "mean" for h in CLV_HORIZONS_H}
    if "won" in ev:
        agg["won"] = "mean"
    t = ev.groupby("is_filled").agg(n=("order_id", "size"), avg_price=("price", "mean"), **{k: (k, v) for k, v in agg.items()})
    return t.reset_index()


def tape_clv(bets: pd.DataFrame, prints: dict, horizons_h=CLV_HORIZONS_H, t_col: str = "ts_entry",
             end_col: str | None = "end_ts", max_stale_h: float = 6.0) -> pd.DataFrame:
    """Tape-based CLV PROXY for historical replays (no archived books exist).

    prints: {key: (ts_sorted, px)} last-print price series of the token actually bought, keyed by bets["clv_key"].
    For each horizon h: the last print in (t_entry, t_entry + h] that is no older than `max_stale_h` at t+h, and
    only when t+h is not after the scheduled end (so resolution prints never leak in). clv = that price - entry
    price. This is a PROXY: prints bounce between bid and ask and thin markets go stale; it is not the
    mid-based live CLV the recorder measures. Columns added: tclv_{h}h (NaN when no qualifying print).
    """
    out = bets.copy()
    t = out[t_col].to_numpy(float)
    px0 = out["price"].to_numpy(float)
    end = out[end_col].to_numpy(float) if end_col and end_col in out else np.full(len(out), np.inf)
    keys = out["clv_key"].to_numpy()
    for h in horizons_h:
        v = np.full(len(out), np.nan)
        for i in range(len(out)):
            s_ = prints.get(keys[i])
            th = t[i] + h * 3600
            if s_ is None or th > end[i]:
                continue
            ts, px = s_
            j = np.searchsorted(ts, th, side="right") - 1
            if j >= 0 and ts[j] > t[i] and th - ts[j] <= max_stale_h * 3600:
                v[i] = px[j] - px0[i]
        out[f"tclv_{h}h"] = v
    return out


def tape_clv_summary(b: pd.DataFrame, by: list[str], horizons_h=CLV_HORIZONS_H, n_draws: int = 2000, seed: int = 7) -> pd.DataFrame:
    """Mean tape-CLV proxy per group with two-way cluster bootstrap CI and coverage (share of bets with a print)."""
    rows = []
    for key, g in b.groupby(by, observed=True, dropna=False):
        key = key if isinstance(key, tuple) else (key,)
        r = dict(zip(by, key)); r["n"] = len(g)
        for h in horizons_h:
            x = g.dropna(subset=[f"tclv_{h}h"])
            r[f"cov_{h}h"] = len(x) / len(g) if len(g) else np.nan
            if len(x) < 5:
                continue
            rng = np.random.default_rng(seed)
            ec, ne = pd.factorize(x["event"])[0], x["event"].nunique()
            tc, nt = pd.factorize(x["tcluster"])[0], x["tcluster"].nunique()
            v = x[f"tclv_{h}h"].to_numpy(float)
            bs = np.empty(n_draws)
            for k in range(n_draws):
                w = np.bincount(rng.integers(0, ne, ne), minlength=ne)[ec] * np.bincount(rng.integers(0, nt, nt), minlength=nt)[tc]
                bs[k] = (w * v).sum() / w.sum() if w.sum() > 0 else np.nan
            r[f"tclv_{h}h"] = float(v.mean()); r[f"tclv_{h}h_rel"] = float((v / x["price"].to_numpy(float)).mean())
            r[f"tclv_{h}h_lo"], r[f"tclv_{h}h_hi"] = float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))
            r[f"tclv_{h}h_ppos"] = float(np.nanmean(bs > 0))
        rows.append(r)
    return pd.DataFrame(rows)
