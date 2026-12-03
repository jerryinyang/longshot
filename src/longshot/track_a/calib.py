"""Stage 2.1 — population calibration of 80c-99.5c favorite BUY fills held to resolution.

Run (server): python -m longshot.track_a.calib [--draws 2000]
Writes {OUT}/stage2/calibration.csv (long table), calibration_exclusions.csv, favs.parquet (fill-level, reused later).

Every filter is applied before / independently of the outcome (rule 2); exclusion counts are logged split by
`won` so symmetry is auditable. Strata use only ex-ante fields (rule 1). CIs: Owen two-way cluster bootstrap
over canonical_event x settlement_week (rule 9). Both unweighted and stratum-weighted tables (rule 7).
"""
from __future__ import annotations

import argparse
import os

import numpy as np
import pandas as pd

from .common import DATA, OUT, WEEK, band_of, lock_split, tts_bucket, twoway_boot


def load_favs() -> tuple[pd.DataFrame, pd.DataFrame]:
    m = pd.read_parquet(f"{DATA}/markets.parquet")
    t = pd.read_parquet(f"{DATA}/tape.parquet")
    f = t[t.buy & (t.price >= 0.80 - 1e-9) & (t.price <= 0.995 + 1e-9)].copy()
    mm = m.set_index("mkt")
    for c in ("category", "neg_risk", "winner_index", "closed_time_ts", "end_date_ts", "sched_ts", "event",
              "fee_rate", "weight", "tier"):
        f[c] = f.mkt.map(mm[c]).to_numpy()
    f["won"] = (f.oi == f.winner_index).astype("int8")
    excl = []

    def drop(mask, why):
        g = f[mask]
        excl.append(dict(filter=why, fills=len(g), usd=float((g.price * g["size"]).sum()),
                         fills_won=int(g.won.sum()), fills_lost=int((1 - g.won).sum()),
                         hit_rate_excluded=float(g.won.mean()) if len(g) else np.nan,
                         hit_rate_kept=float(f[~mask].won.mean())))
        return f[~mask].copy()

    f = drop(f.ts.to_numpy() >= f.closed_time_ts.to_numpy(), "fill_at_or_after_realised_close")
    f = drop(~np.isfinite(f.sched_ts.to_numpy()), "no_scheduled_clock")
    px, sz = f.price.to_numpy(float), f["size"].to_numpy(float)
    f["usd"] = px * sz
    f["fee"] = np.where(f.taker, sz * f.fee_rate.fillna(0).to_numpy() * px * (1 - px), 0.0)
    f["cost"] = f.usd + f.fee
    f["pnl_gross"] = sz * f.won - f.usd
    f["pnl"] = f.pnl_gross - f.fee
    lock, pre, lag = lock_split(f.ts, f.end_date_ts, f.closed_time_ts)
    f["lock_d"], f["pre_d"], f["lag_d"] = lock, pre, lag
    f["capd"] = f.cost * lock                         # USDC-days locked
    f["capd_f1"] = f.cost * np.maximum(lock, 1.0)     # with a 1-day redeployment floor
    f["tts_h"] = (f.sched_ts - f.ts) / 3600
    f["band"] = band_of(f.price)
    f["tts"] = tts_bucket(f.tts_h)
    f["week"] = (f.closed_time_ts // WEEK).astype("int64")
    f["role"] = np.where(f.taker, "taker", "maker")
    f["structure"] = np.where(f.neg_risk, "negrisk", "binary")
    f["fee_regime"] = np.where(f.fee_rate.fillna(0) > 0, "fee_market", "fee_free")
    q = pd.to_datetime(f.ts, unit="s").dt.to_period("Q").astype(str)
    f["entry_q"] = q
    return f, pd.DataFrame(excl)


SUMS = ["pnl", "pnl_gross", "cost", "usd", "fee", "capd", "capd_f1", "shares", "win_shares", "pre_cd", "lag_cd"]


def summarize(g: pd.DataFrame, draws: int, wcol: str | None) -> dict:
    w = g[wcol].to_numpy(float) if wcol else np.ones(len(g))
    d = pd.DataFrame(dict(event=g.event.to_numpy(), week=g.week.to_numpy(), mkt=g.mkt.to_numpy(),
                          pnl=w * g.pnl, pnl_gross=w * g.pnl_gross, cost=w * g.cost, usd=w * g.usd, fee=w * g.fee,
                          capd=w * g.capd, capd_f1=w * g.capd_f1, shares=w * g["size"], win_shares=w * g["size"] * g.won,
                          pre_cd=w * g.cost * g.pre_d, lag_cd=w * g.cost * g.lag_d))
    s = d[SUMS].sum()
    cells = d.groupby(["event", "week"], sort=False)[SUMS].sum().reset_index()
    lo, hi, pp = twoway_boot(cells, "pnl", "cost", draws)
    ylo, yhi, _ = twoway_boot(cells, "pnl", "capd", draws, scale=365.0)
    ev_pnl = d.groupby("event").pnl.sum().sort_values(ascending=False)
    ex3 = d[~d.event.isin(ev_pnl.index[:3])]
    mk = g.groupby("mkt").won.first()
    return dict(
        n_fills=len(g), n_markets=g.mkt.nunique(), n_events=g.event.nunique(), n_weeks=g.week.nunique(),
        usd=s.usd, avg_price=s.usd / s.shares, hit_rate=s.win_shares / s.shares,
        hit_edge_pp=100 * (s.win_shares / s.shares - s.cost / s.shares),
        roi_gross=s.pnl_gross / s.usd, roi_net=s.pnl / s.cost, roi_lo=lo, roi_hi=hi, p_roi_pos=pp,
        fee_drag=s.fee / s.cost,
        lock_days=s.capd / s.cost, pre_end_days=s.pre_cd / s.cost, settle_lag_days=s.lag_cd / s.cost,
        yield_ann=365 * s.pnl / s.capd if s.capd > 0 else np.nan, yield_lo=ylo, yield_hi=yhi,
        yield_ann_floor1d=365 * s.pnl / s.capd_f1 if s.capd_f1 > 0 else np.nan,
        yield_ann_no_settle_lag=365 * s.pnl / s.pre_cd if s.pre_cd > 0 else np.nan,
        n_losing_markets=int((mk == 0).sum()), roi_ex_top3_events_DIAGNOSTIC=ex3.pnl.sum() / ex3.cost.sum() if len(ex3) else np.nan)


TABLES = {
    "band": [], "band_role": ["role"], "band_category": ["category"], "band_structure": ["structure"],
    "band_tts": ["tts"], "band_fee_regime": ["fee_regime"], "band_quarter": ["entry_q"],
    "band_category_tts": ["category", "tts"], "band_role_structure": ["role", "structure"],
    "band_role_tts": ["role", "tts"],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=2000)
    a = ap.parse_args()
    os.makedirs(f"{OUT}/stage2", exist_ok=True)
    f, excl = load_favs()
    excl.to_csv(f"{OUT}/stage2/calibration_exclusions.csv", index=False, float_format="%.6g")
    print(excl.to_string(index=False))
    f.drop(columns=["wallet"]).to_parquet(f"{OUT}/stage2/favs.parquet")
    f["all"] = "80-99.5c"
    f["p90"] = np.where(f.price >= 0.90 - 1e-9, "90-99.5c", "80-90c")
    rows = []
    for bcol in ("band", "p90", "all"):
        for name, keys in TABLES.items():
            if bcol != "band" and name in ("band_category_tts", "band_role_tts", "band_quarter"):
                if not (bcol == "p90" and name in ("band_category_tts", "band_quarter")):
                    continue
            for kv, g in f.groupby([bcol] + keys, observed=True):
                if g.mkt.nunique() < 5:
                    continue
                kv = kv if isinstance(kv, tuple) else (kv,)
                key = "|".join(str(x) for x in kv[1:]) or "all"
                for wname, wcol in (("unweighted", None), ("stratum_weighted", "weight")):
                    rows.append(dict(table=name.replace("band", bcol if bcol != "band" else "band"), band=str(kv[0]), key=key,
                                     weighting=wname, **summarize(g, a.draws, wcol)))
        print(bcol, len(rows), flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(f"{OUT}/stage2/calibration.csv", index=False, float_format="%.6g")
    pd.set_option("display.width", 250)
    show = ["band", "key", "weighting", "n_fills", "n_markets", "usd", "avg_price", "hit_rate", "roi_net", "roi_lo", "roi_hi",
            "p_roi_pos", "lock_days", "pre_end_days", "settle_lag_days", "yield_ann", "yield_lo", "yield_hi", "yield_ann_floor1d", "n_losing_markets"]
    for tname in ("band", "p90", "all", "band_role", "p90_category", "p90_tts", "p90_structure"):
        print("\n==", tname); print(out[out.table == tname][show].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
