"""Phase 5 — Model A2 (synthetic long-shot ladder) replay on the causal A1 leg pool.

Run (server): python -m longshot.track_a.a2
A ladder ring-fences a micro-stake and rolls it ALL-IN through k consecutive A1 legs (zero native-combo vig).
Legs are the FILLED positions of a causal A1 replay variant (so every leg already obeys the <= t0 gate / > t0 fill
contract). Two estimators:
  chronological  start a ladder every Monday; leg j+1 is the first A1 fill whose fill time is after leg j resolved
                 (capital can only be re-used once it is redeemable — realised closedTime, rule 8). Gives calendar
                 time and censoring (ladders that run out of history are reported, not dropped or counted as wins).
  iid_bootstrap  10,000 ladders per k with legs drawn with replacement from the pool (cluster-blind; shown only to
                 separate the per-leg-edge arithmetic from path luck).
Comparator: the same legs staked at a flat fraction of a bankroll (fractional-Kelly singles), i.e. sum of leg ROIs.
The ladder stake is assumed small against leg capacity (median leg fill is reported so the reader can check).
Writes {OUT}/phase5/a2_ladders.csv, a2_ladder_paths.parquet, a2_leg_pools.csv.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .common import OUT, WEEK

POOLS = {"taker_all_tts": "A1_base_taker", "taker_tts<=30d": "A1_taker_ttsle30d", "taker_tts<=7d": "A1_taker_ttsle7d",
         "passive_tts<=7d": "A1_passive_ttsle7d", "passive_all_tts": "A1_base_passive"}
KS = (5, 10, 25, 45, 75)


def chrono(legs: pd.DataFrame, k: int) -> pd.DataFrame:
    legs = legs.sort_values("t_fill").reset_index(drop=True)
    tf, tc = legs.t_fill.to_numpy(), legs.closed_time_ts.to_numpy()
    mult = (legs.shares / legs.cost).to_numpy() * legs.won.to_numpy()
    starts = np.arange((int(tf.min()) // WEEK + 1) * WEEK, int(tf.max()), WEEK)
    rows = []
    for s in starts:
        t, w, n = s, 1.0, 0
        while n < k:
            j = np.searchsorted(tf, t, "right")
            if j >= len(tf):
                break
            w *= mult[j]; n += 1; t = tc[j]
            if w == 0:
                break
        status = "bust" if w == 0 else ("complete" if n == k else "censored")
        rows.append(dict(start=s, legs_done=n, multiple=w, status=status, days=(t - s) / 86400))
    return pd.DataFrame(rows)


def main(n_boot: int = 10_000):
    rng = np.random.default_rng(11)
    out, paths, pools = [], [], []
    for pname, fname in POOLS.items():
        d = pd.read_parquet(f"{OUT}/phase5/a1_positions_{fname}.parquet")
        legs = d[d.filled].copy()
        for period in ("all", "test"):
            L = legs if period == "all" else legs[legs.period == "test"]
            if len(L) < 30:
                continue
            r = (L.pnl / L.cost).to_numpy()
            mult = 1 + r
            pools.append(dict(pool=pname, period=period, n_legs=len(L), n_events=L.event.nunique(), win_rate=float(L.won.mean()),
                              mean_leg_roi=float(r.mean()), dollar_roi=float(L.pnl.sum() / L.cost.sum()), mean_win_multiple=float(mult[mult > 0].mean()),
                              median_leg_cost_usd=float(L.cost.median()), median_lock_days=float(L.lock_d.median()),
                              legs_for_3x=float(np.log(3) / np.log(mult[mult > 0].mean())), legs_for_10x=float(np.log(10) / np.log(mult[mult > 0].mean())),
                              legs_for_20x=float(np.log(20) / np.log(mult[mult > 0].mean()))))
            for k in KS:
                c = chrono(L, k)
                c["pool"], c["period"], c["k"] = pname, period, k
                paths.append(c)
                done = c[c.status != "censored"]
                b = mult[rng.integers(0, len(mult), (n_boot, k))].prod(1)
                out.append(dict(pool=pname, period=period, k=k, n_ladders=len(c), censored_share=float((c.status == "censored").mean()),
                                chrono_p_complete=float((done.status == "complete").mean()) if len(done) else np.nan,
                                chrono_p_bust=float((done.status == "bust").mean()) if len(done) else np.nan,
                                chrono_mean_multiple=float(done.multiple.mean()) if len(done) else np.nan,
                                chrono_ev_per_dollar=float(done.multiple.mean() - 1) if len(done) else np.nan,
                                chrono_median_days_complete=float(c.days[c.status == "complete"].median()) if (c.status == "complete").any() else np.nan,
                                payout_if_complete=float(c.multiple[c.status == "complete"].mean()) if (c.status == "complete").any() else np.nan,
                                iid_p_complete=float((b > 0).mean()), iid_mean_multiple=float(b.mean()), iid_ev_per_dollar=float(b.mean() - 1),
                                iid_payout_if_complete=float(b[b > 0].mean()) if (b > 0).any() else np.nan,
                                compound_formula_multiple=float(mult.mean() ** k),
                                flat_singles_ev_per_dollar_staked=float(r.mean()), flat_singles_sum_roi_k_legs=float(k * r.mean()),
                                flat_singles_p_any_loss_in_k=float(1 - (mult > 0).mean() ** k)))
    pd.DataFrame(out).to_csv(f"{OUT}/phase5/a2_ladders.csv", index=False, float_format="%.6g")
    pd.DataFrame(pools).to_csv(f"{OUT}/phase5/a2_leg_pools.csv", index=False, float_format="%.6g")
    pd.concat(paths).to_parquet(f"{OUT}/phase5/a2_ladder_paths.parquet")
    pd.set_option("display.width", 250)
    print(pd.DataFrame(pools).round(4).to_string(index=False))
    print(pd.DataFrame(out)[["pool", "period", "k", "n_ladders", "censored_share", "chrono_p_complete", "chrono_mean_multiple", "chrono_median_days_complete",
                             "payout_if_complete", "iid_p_complete", "iid_mean_multiple", "compound_formula_multiple", "flat_singles_sum_roi_k_legs"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
