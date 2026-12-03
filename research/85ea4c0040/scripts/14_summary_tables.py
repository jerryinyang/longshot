"""Stage 2 / step 14: summary tables used by the write-ups.

 a. registry_robust_vs_rest.csv   - behavioural medians, robust-directional vs other qualifying wallets
 b. cohort_positions_*.csv        - long-shot economics of the outcome-agnostic wallet cohort over
                                    their complete histories (category, band, exit mode, side, quarter)
 c. registry_robust_by_category.csv
 d. maker share of sampled long-shot buys: robust wallets vs everyone else
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, PROC

TAB = os.path.join(ROOT, "stage2_polymarket", "tables")
r = pd.read_csv(os.path.join(TAB, "registry_all.csv"))
pv = pd.read_csv(os.path.join(TAB, "registry_priority_verified.csv"))
rd = set(pv[pv.robust_directional].wallet); st = set(pv[pv.f_structural].wallet)
q = r[r.qualifies].copy()
q["group"] = np.where(q.wallet.isin(rd), "robust_directional", np.where(q.wallet.isin(st), "structural", np.where(q.ls_roi > 0, "other_profitable", "unprofitable")))
q["conc"] = q.max_stake / q.ls_cost
cols = ["ls_events", "ls_cost", "ls_roi", "roi_ex_top1", "win_z", "mean_px", "ultra_share", "hold_share", "swing_share", "neg_risk_share", "yes_share", "no_share",
        "top_cat_share", "med_stake", "conc", "top_event_pnl_share", "last_min_share", "ls_focus", "two_sided_share_all"]
a = q.groupby("group")[cols].median().T
a.loc["wallets"] = q.groupby("group").size()
a.to_csv(os.path.join(TAB, "registry_robust_vs_rest.csv"))
pd.set_option("display.width", 220); pd.set_option("display.float_format", "{:.3f}".format)
print(a)
c = pv[pv.robust_directional].groupby("top_cat").agg(wallets=("wallet", "size"), cost=("ls_cost", "sum"), pnl=("ls_pnl", "sum"), med_roi=("ls_roi", "median"),
                                                     med_roi_ex_top3=("roi_ex_top3", "median"), med_hold_share=("hold_share", "median"), med_px=("mean_px", "median"), med_stake=("med_stake", "median"))
c.to_csv(os.path.join(TAB, "registry_robust_by_category.csv")); print(c)

P = pd.read_parquet(os.path.join(PROC, "ls_positions.parquet"))
P = P[P.clean_ls]
samp = set(r[r.cohort.str.contains("sample") & ~r.f_market_maker & ~r.truncated].wallet)
C = P[P.wallet.isin(samp)].copy()
C["side"] = C.outcome.astype(str).str.lower().map(lambda x: x.upper() if x in ("yes", "no") else "named")
C["qtr"] = pd.to_datetime(C.first_entry_at, unit="s").dt.to_period("Q").astype(str)
C["stake_tier"] = pd.cut(C.cost, [10, 100, 1000, 1e4, 1e9], labels=["$10-100", "$100-1k", "$1k-10k", ">$10k"], include_lowest=True).astype(str)
C["nr"] = C.negative_risk.fillna(False).astype(bool)
rng = np.random.default_rng(2)


def agg(d, by):
    out = []
    for k, x in d.groupby(by):
        w = x.groupby("wallet").agg(c=("cost", "sum"), p=("pnl", "sum"))
        idx = rng.integers(0, len(w), (300, len(w))) if len(w) >= 10 else None
        ci = np.percentile(w.p.values[idx].sum(1) / w.c.values[idx].sum(1), [5, 95]) if idx is not None else (np.nan, np.nan)
        out.append(dict(zip(by, k if isinstance(k, tuple) else (k,)), positions=len(x), wallets=len(w), events=x.ev.nunique(), cost=x.cost.sum(), roi=x.pnl.sum() / x.cost.sum(),
                        ci5=ci[0], ci95=ci[1], hold_cf_roi=x.hold_pnl.sum() / x.cost.sum(), hit=x.won.mean(), mean_px=x.cost.sum() / x.total_size.sum(),
                        wallet_share_pos=(w.p > 0).mean()))
    return pd.DataFrame(out)


print("cohort positions:", len(C), "wallets", C.wallet.nunique(), f"cost ${C.cost.sum()/1e6:.1f}M roi {C.pnl.sum()/C.cost.sum():.3f}")
for by in (["category"], ["band"], ["exit_mode"], ["side"], ["nr", "band"], ["stake_tier"], ["qtr"], ["category", "band"]):
    t = agg(C, by); t.to_csv(os.path.join(TAB, "cohort_positions_" + "_".join(by) + ".csv"), index=False)
    print("\n", by); print(t.to_string(index=False))

sp = pd.read_parquet(os.path.join(PROC, "sample_positions.parquet"))
sp = sp[sp.clean_ls]
sp["grp"] = np.where(sp.proxy_wallet.str.lower().isin(rd), "robust_directional", "everyone_else")
m = sp.groupby("grp").apply(lambda x: pd.Series({"positions": len(x), "wallets": x.proxy_wallet.nunique(), "maker_share_usd": x.mk_busd.sum() / x.busd.sum(),
                                                 "roi": x.pnl.sum() / x.busd.sum(), "full_exit_share": (x.exit_mode == "full_exit").mean()}), include_groups=False)
m.to_csv(os.path.join(TAB, "sample_maker_share_robust_vs_rest.csv")); print(m)
