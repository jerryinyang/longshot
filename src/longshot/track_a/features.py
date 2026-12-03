"""Causal (<= t0, strictly-before) per-fill features for favorite fills, built from the full tape.

Run (server): python -m longshot.track_a.features
Reads {OUT}/stage2/favs.parquet + tape; writes {OUT}/stage2/favs_feat.parquet.

All features read prints with ts STRICTLY BEFORE the fill's ts (rule 3), so same-second prints never leak:
  cumvol_sh    taker share volume printed before the fill (Gamma-native share unit, rule 7)
  age_d        days since the market's first print
  lo24 / lo72  minimum implied price of the bought token over the previous 24h / 72h (NaN if no prior print)
  n24          number of prints in the previous 24h
  usd24        taker USD printed in the previous 24h
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .common import DATA, OUT


def market_features(ts, p0, size, taker, q_ts, q_oi):
    """ts ascending prints of one market (p0 = implied price of outcome 0); q_* = favorite fills to annotate."""
    n = len(ts)
    tk_sh = np.where(taker, size, 0.0)
    cum_sh = np.r_[0.0, np.cumsum(tk_sh)]
    cum_usd = np.r_[0.0, np.cumsum(np.where(taker, size * np.where(p0 > 0, p0, 0), 0.0))]
    hi = np.searchsorted(ts, q_ts, "left")                  # prints strictly before the fill
    out = dict(cumvol_sh=cum_sh[hi], age_d=np.where(hi > 0, (q_ts - ts[0]) / 86400, 0.0))
    pad = np.r_[p0, p0[-1] if n else 0.0]                   # reduceat needs indices < len
    for name, win in (("24", 86400), ("72", 3 * 86400)):
        lo = np.searchsorted(ts, q_ts - win, "left")
        mn = np.full(len(q_ts), np.nan)
        mx = np.full(len(q_ts), np.nan)
        ok = hi > lo                                        # empty window -> NaN
        if ok.any():
            idx = np.empty(2 * int(ok.sum()), dtype=np.int64)
            idx[0::2], idx[1::2] = lo[ok], hi[ok]
            mn[ok] = np.minimum.reduceat(pad, idx)[0::2]
            mx[ok] = np.maximum.reduceat(pad, idx)[0::2]
        out["lo" + name] = np.where(q_oi == 0, mn, 1 - mx)  # min implied price of the bought token
        if name == "24":
            out["n24"] = (hi - lo).astype(float)
            out["usd24"] = cum_usd[hi] - cum_usd[lo]
    return out


def main():
    f = pd.read_parquet(f"{OUT}/stage2/favs.parquet")
    t = pd.read_parquet(f"{DATA}/tape.parquet", columns=["mkt", "ts", "price", "size", "oi", "taker"])
    t = t[(t.price > 0) & (t.price < 1)]
    t["p0"] = np.where(t.oi == 0, t.price, 1 - t.price).astype("float64")
    f = f.sort_values(["mkt", "ts"], kind="stable").reset_index(drop=True)
    cols = {k: np.full(len(f), np.nan) for k in ("cumvol_sh", "age_d", "lo24", "lo72", "n24", "usd24")}
    tg = {k: (g.ts.to_numpy(), g.p0.to_numpy(), g["size"].to_numpy(float), g.taker.to_numpy()) for k, g in t.groupby("mkt", sort=False)}
    fm = f.mkt.to_numpy()
    bounds = np.flatnonzero(np.r_[True, fm[1:] != fm[:-1], True])
    for a, b in zip(bounds[:-1], bounds[1:]):
        ts, p0, sz, tk = tg[fm[a]]
        r = market_features(ts, p0, sz, tk, f.ts.to_numpy()[a:b], f.oi.to_numpy()[a:b])
        for k in cols:
            cols[k][a:b] = r[k]
    for k, v in cols.items():
        f[k] = v
    f.to_parquet(f"{OUT}/stage2/favs_feat.parquet")
    print(f[list(cols)].describe().round(3).to_string())


if __name__ == "__main__":
    main()
