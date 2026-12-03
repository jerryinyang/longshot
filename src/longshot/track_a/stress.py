"""Phase 5 — 10,000-path correlated left-tail stress Monte Carlo for Model A1 (reuses longshot.mc engines).

Run (server): python -m longshot.track_a.stress
For each A1 replay variant the weekly opportunity sets (positions grouped by settlement week, stakes f = cost / B as
actually sized under the caps) are block-bootstrapped over a 52-week horizon and outcomes are RE-DRAWN:
  upset probability of a position  u_i = m * c * (1 - price_eff_i)
     c = realised/implied upset ratio of that variant (so m=1 reproduces its historical upset rate),
     m in {1, 2, 3} = the 1x / 2x / 3x upset-rate stress of plan §4.4,
  one-factor Gaussian copula inside each (settlement week x category) cluster with correlation rho in {0, 0.05, 0.30};
  positions of the same event share one uniform (re-entries in a market win or lose together).
`scale` multiplies every stake (1 = the replay's realised sizing; 4 = hypothetical 4x capacity) to show where the
caps stop protecting. Also runs the empirical (realised-outcome) block bootstrap.
Writes {OUT}/phase5/a1_stress_mc.csv.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .. import mc
from .common import OUT

VARIANTS = ["A1_base_taker", "A1_base_passive", "A1_passive_excl_types", "A1_taker_ttsle30d"]
RF, HURDLE = 0.045, 0.10


def frame(d: pd.DataFrame, m: float) -> tuple[pd.DataFrame, float]:
    f = d[d.filled].copy()
    eff = (f.cost / f.shares).to_numpy()
    c = (1 - (f.shares * f.won).sum() / f.shares.sum()) / (1 - f.cost.sum() / f.shares.sum())
    u = np.clip(m * c * (1 - eff), 1e-6, 0.999)
    b = pd.DataFrame(dict(week=f.week.to_numpy(), f=f.f.to_numpy(), pnl=f.pnl.to_numpy(), cost=f.cost.to_numpy(), price=eff,
                          fee_rate=0.0, mode="passive", q_fair=1 - u, event=f.event.to_numpy(),
                          dep_group=f.week.astype(str).to_numpy() + "|" + f.category.to_numpy(), dep_kind="indep", dep_rank=0.0))
    return b, float(c)


def main(n_paths: int = 10_000):
    rows = []
    for v in VARIANTS:
        d = pd.read_parquet(f"{OUT}/phase5/a1_positions_{v}.parquet")
        for period in ("all", "test"):
            g = d if period == "all" else d[d.period == "test"]
            if g.filled.sum() < 50:
                continue
            b1, c = frame(g, 1.0)
            weeks = list(range(int(b1.week.min()), int(b1.week.max()) + 1))
            e = mc.empirical_mc(b1, n_paths=n_paths, all_weeks=weeks)
            rows.append({**e, **dict(variant=v, period=period, engine="empirical", upset_mult=np.nan, rho=np.nan, scale=1.0, upset_ratio_c=c)})
            for scale in (1.0, 4.0):
                for m in (1.0, 2.0, 3.0):
                    for rho in (0.0, 0.05, 0.30):
                        b, _ = frame(g, m)
                        s = mc.parametric_mc(b, n_paths=n_paths, rho=max(rho, 1e-9), kappa=1.0, all_weeks=weeks, stake_scale=scale)
                        rows.append({**s, **dict(variant=v, period=period, engine="parametric", upset_mult=m, rho=rho, scale=scale, upset_ratio_c=c)})
            print(v, period, flush=True)
    o = pd.DataFrame(rows)
    o["median_return_52w"] = o.final_median - 1
    o["p05_return_52w"] = o.final_p05 - 1
    o["beats_rf_4.5pct_median"] = o.median_return_52w > RF
    o["beats_hurdle_10pct_median"] = o.median_return_52w > HURDLE
    o["survives"] = (o.p_dd50 < 0.10) & (o.p_ruin < 0.01)
    o.to_csv(f"{OUT}/phase5/a1_stress_mc.csv", index=False, float_format="%.6g")
    pd.set_option("display.width", 250)
    print(o[["variant", "period", "engine", "upset_mult", "rho", "scale", "upset_ratio_c", "median_return_52w", "p05_return_52w", "p_loss", "dd_median", "dd_p95",
             "p_dd35", "p_dd50", "p_ruin", "beats_hurdle_10pct_median", "survives"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
