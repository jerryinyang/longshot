"""Stage 2.4b — cross-event dependence among simultaneously open 90c+ favorites.

Run (server): python -m longshot.track_a.corr
Unit = one market; its favorite is the outcome priced >= 0.90 at an EX-ANTE snapshot: the last 3-hour price-path
bucket at or before (scheduled clock - 24h)  (prior/price_paths.parquet, 7,200 markets, 600 per category, Cycle 1).
upset_i = favorite lost; q_i = 1 - favorite price (market-implied upset probability).
Standardised residual z_i = (upset_i - q_i) / sqrt(q_i (1 - q_i)).  Mean of z_i z_j over pairs in the same cluster
estimates the excess pairwise upset correlation; clusters: same event, same scheduled day x category, same
scheduled week x category, same scheduled week (any category). Joint-win lift = P(both win) / (P(win_i) P(win_j))
tests the positive-correlation combo hypothesis. CIs: bootstrap over scheduled weeks (2,000 draws).
Writes {OUT}/stage2/upset_correlation.csv, upset_overdispersion.csv, fav_snapshots.parquet.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .common import DATA, OUT, WEEK, sched_ts


def snapshots(lead_h: float = 24.0) -> pd.DataFrame:
    m = pd.read_parquet(f"{DATA}/prior/sample_paths.parquet")
    p = pd.read_parquet(f"{DATA}/prior/price_paths.parquet").sort_values(["condition_id", "timestamp"])
    m["sched"] = sched_ts(m.category, m.game_start_ts, m.end_date_ts)
    m = m[np.isfinite(m.sched) & (m.winner_index >= 0)]
    p = p.merge(m[["condition_id", "sched", "closed_time_ts"]], on="condition_id")
    # bucket timestamp = bucket start; the bucket's price is only known at its end -> require end <= sched - lead
    p = p[(p.timestamp + p.resolution_seconds <= p.sched - lead_h * 3600) & (p.timestamp < p.closed_time_ts)]
    last = p.groupby("condition_id").tail(1)[["condition_id", "price", "timestamp"]]
    s = m.merge(last, on="condition_id")
    s["fav_index"] = np.where(s.price >= 0.5, 0, 1)
    s["fav_price"] = np.where(s.price >= 0.5, s.price, 1 - s.price)
    s = s[(s.fav_price >= 0.90) & (s.fav_price <= 0.995)].copy()
    s["upset"] = (s.fav_index != s.winner_index).astype(int)
    s["q"] = 1 - s.fav_price
    s["z"] = (s.upset - s.q) / np.sqrt(s.q * (1 - s.q))
    s["event"] = s.event_id.fillna(s.condition_id)
    s["day"] = (s.sched // 86400).astype(int)
    s["week"] = (s.sched // WEEK).astype(int)
    return s


def pair_stats(s: pd.DataFrame, keys: list[str]):
    """Sum over within-cluster pairs of z_i z_j, pair count, joint win count and product-of-marginal wins."""
    g = s.groupby(keys)
    n = g.z.size()
    sz = g.z.sum(); szz = g.z.apply(lambda x: (x ** 2).sum())
    zz = (sz ** 2 - szz) / 2
    pairs = n * (n - 1) / 2
    w = 1 - s.upset
    sw = w.groupby([s[k] for k in keys]).sum()
    joint = sw * (sw - 1) / 2
    pw = 1 - s.q
    spw = pw.groupby([s[k] for k in keys]).sum(); spw2 = (pw ** 2).groupby([s[k] for k in keys]).sum()
    exp_joint = (spw ** 2 - spw2) / 2
    d = pd.DataFrame(dict(zz=zz, pairs=pairs, joint=joint, exp_joint=exp_joint, n=n)).reset_index()
    return d[d.pairs > 0]


def main(draws: int = 2000):
    s = snapshots()
    s.drop(columns=[c for c in s.columns if s[c].dtype == object and c not in ("condition_id", "category", "event", "question")]).to_parquet(f"{OUT}/stage2/fav_snapshots.parquet")
    print("favorite snapshots (T-24h, 90-99.5c):", len(s), "upsets", int(s.upset.sum()), "implied", round(s.q.sum(), 1))
    rng = np.random.default_rng(7)
    rows = []
    specs = {"same_event": ["event"], "same_day_x_category": ["day", "category"], "same_week_x_category": ["week", "category"],
             "same_week_any_category": ["week"]}
    for name, keys in specs.items():
        subsets = [("all", s)] + ([(c, g) for c, g in s.groupby("category")] if name != "same_week_any_category" else [])
        for sub, g in subsets:
            kk = keys if "week" in keys else keys + ["week"]
            d = pair_stats(g, kk)
            if d.pairs.sum() < 30:
                continue
            wk = d.groupby("week")[["zz", "pairs", "joint", "exp_joint"]].sum()
            a = wk.to_numpy()
            idx = rng.integers(0, len(a), (draws, len(a)))
            b = a[idx].sum(1)
            rho = b[:, 0] / b[:, 1]; lift = b[:, 2] / b[:, 3]
            rows.append(dict(cluster=name, subset=sub, n_markets=int(g.condition_id.nunique()), n_clusters=len(d), n_pairs=int(d.pairs.sum()),
                             rho_upset=d.zz.sum() / d.pairs.sum(), rho_lo=np.nanpercentile(rho, 2.5), rho_hi=np.nanpercentile(rho, 97.5),
                             p_rho_pos=float(np.nanmean(rho > 0)),
                             joint_win_rate=d.joint.sum() / d.pairs.sum(), product_of_marginals=d.exp_joint.sum() / d.pairs.sum(),
                             joint_win_lift=d.joint.sum() / d.exp_joint.sum(), lift_lo=np.nanpercentile(lift, 2.5), lift_hi=np.nanpercentile(lift, 97.5)))
    o = pd.DataFrame(rows)
    o.to_csv(f"{OUT}/stage2/upset_correlation.csv", index=False, float_format="%.6g")
    # overdispersion of weekly upset counts vs independent Bernoulli(q_i)
    od = []
    for name, keys in (("week", ["week"]), ("week_x_category", ["week", "category"])):
        g = s.groupby(keys).agg(n=("upset", "size"), upsets=("upset", "sum"), exp=("q", "sum"), var_indep=("q", lambda x: (x * (1 - x)).sum()))
        g = g[g.n >= 5]
        od.append(dict(cluster=name, n_clusters=len(g), mean_n=g.n.mean(), upsets=int(g.upsets.sum()), expected_upsets=g.exp.sum(),
                       obs_var_of_surprise=((g.upsets - g.exp) ** 2).mean(), indep_var=g.var_indep.mean(),
                       variance_ratio=((g.upsets - g.exp) ** 2).mean() / g.var_indep.mean(),
                       max_upset_share_in_cluster=(g.upsets / g.n).max(), p99_upset_share=(g.upsets / g.n).quantile(0.99)))
    pd.DataFrame(od).to_csv(f"{OUT}/stage2/upset_overdispersion.csv", index=False, float_format="%.6g")
    cal = s.groupby("category").agg(n=("upset", "size"), upset_rate=("upset", "mean"), implied=("q", "mean")).round(4)
    cal.to_csv(f"{OUT}/stage2/fav_snapshot_calibration.csv")
    pd.set_option("display.width", 220)
    print(o.round(4).to_string(index=False)); print(pd.DataFrame(od).round(4).to_string(index=False)); print(cal.to_string())


if __name__ == "__main__":
    main()
