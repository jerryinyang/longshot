"""Stage 2.3b — rule 6: fully paginated structural-operation counts for every screen-OK favorite wallet.

Run (server): python -m longshot.track_a.wallets_struct
For each wallet, walks /activity with type=CONVERSION, SPLIT and MERGE to the end (no page cap; `truncated` would be
recorded if a cap were ever hit). A wallet is flagged STRUCTURAL when converted + split USDC exceeds 10% of its
favorite cost: its avg_price-based cost can be distorted, so it is reported separately from directional base rates.
Writes {OUT}/stage2/wallet_structural.csv and wallet_base_rates_post_structural.csv.
"""
from __future__ import annotations

import glob
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from .. import poly
from .common import DATA, OUT


def ops(w: str) -> dict:
    d = dict(wallet=w, truncated=False)
    for typ in ("CONVERSION", "SPLIT", "MERGE"):
        n, usd = 0, 0.0
        for rows, trunc in poly.data_walk("/activity", {"user": w, "limit": 1000, "type": typ}, None):
            d["truncated"] |= trunc
            n += len(rows)
            usd += sum(float(r.get("usdc_size") or 0) for r in rows)
        d[f"n_{typ.lower()}"], d[f"usd_{typ.lower()}"] = n, usd
    return d


def main():
    r = pd.read_csv(f"{OUT}/stage2/wallet_registry.csv")
    ok = r[r.screen == "OK"]
    with ThreadPoolExecutor(6) as ex:
        s = pd.DataFrame(list(ex.map(ops, ok.wallet)))
    s = s.merge(ok[["wallet", "cost", "cohort", "archetype", "pnl", "roi", "ann_return_on_peak", "robust", "peak_concurrent_capital",
                    "yield_ann_locked", "lock_days", "settle_lag_days", "avg_price", "hit_rate", "max_dd_over_peak", "pos_quarter_share"]], on="wallet")
    s["structural_usd_share"] = (s.usd_conversion + s.usd_split) / s.cost
    s["structural"] = s.structural_usd_share > 0.10
    s.to_csv(f"{OUT}/stage2/wallet_structural.csv", index=False, float_format="%.6g")
    rows = []
    for (coh, st), x in s.groupby(["cohort", "structural"]):
        rows.append(dict(cohort=coh, subset="structural" if st else "directional", n_wallets=len(x), n_activity_truncated=int(x.truncated.sum()),
                         cost=x.cost.sum(), pnl=x.pnl.sum(), pooled_roi=x.pnl.sum() / x.cost.sum(), share_profitable=float((x.pnl > 0).mean()),
                         share_ann_return_on_peak_ge_10pct=float((x.ann_return_on_peak >= 0.10).mean()), share_robust=float(x.robust.mean()),
                         n_robust=int(x.robust.sum()), median_roi=x.roi.median(), median_ann_return_on_peak=x.ann_return_on_peak.median(),
                         p75_ann_return_on_peak=x.ann_return_on_peak.quantile(0.75), median_yield_ann_locked=x.yield_ann_locked.median(),
                         median_peak_capital=x.peak_concurrent_capital.median(), max_peak_capital_robust=x.peak_concurrent_capital[x.robust].max() if x.robust.any() else np.nan,
                         median_peak_capital_robust=x.peak_concurrent_capital[x.robust].median() if x.robust.any() else np.nan,
                         median_ann_return_robust=x.ann_return_on_peak[x.robust].median() if x.robust.any() else np.nan,
                         median_lock_days=x.lock_days.median(), median_settle_lag_days=x.settle_lag_days.median(),
                         median_avg_price=x.avg_price.median(), median_hit=x.hit_rate.median(), median_max_dd_over_peak=x.max_dd_over_peak.median()))
    b = pd.DataFrame(rows)
    b.to_csv(f"{OUT}/stage2/wallet_base_rates_post_structural.csv", index=False, float_format="%.6g")
    cov = pd.DataFrame([dict(wallets_listed=450, wallets_pulled=len(glob.glob(f"{DATA}/wallet_positions/*.parquet")),
                             wallets_with_resolved_favorites=len(r), n_positions_truncated=int(r.truncated.sum()),
                             screen_ok=int((r.screen == "OK").sum()), screen_two_sided_mm=int((r.screen == "TWO_SIDED_MM").sum()),
                             screen_low_focus=int((r.screen == "LOW_FAVORITE_FOCUS").sum()), screen_too_few=int((r.screen == "TOO_FEW").sum()),
                             structural_flagged=int(s.structural.sum()), activity_truncated=int(s.truncated.sum()),
                             operator_cluster_wallets=int((r.operator_cluster_size > 1).sum()),
                             median_resolved_coverage=float(r.resolved_coverage.median()))])
    cov.to_csv(f"{OUT}/stage2/wallet_coverage.csv", index=False, float_format="%.6g")
    pd.set_option("display.width", 250)
    print(cov.T.to_string()); print(b.round(4).T.to_string())
    print(s.structural_usd_share.describe().round(4).to_string())


if __name__ == "__main__":
    main()
