"""Stage 2 / step 13: verification pass on the priority registry and base rates.

The positions endpoint reports `avg_price` for the current lot and cumulative `total_size`,
so cost = avg_price x total_size is wrong when (a) tokens were obtained through NegRisk
conversions / splits rather than bought, or (b) a position was closed and re-opened at a
different price. Three tasks:
 1. For every priority wallet (all qualifying expectancy-ok wallets, which strictly includes
    all qualifying robust wallets): paginate CONVERSION / SPLIT / MERGE activity rows in full
    (up to max_pages=50, i.e., 50,000 ops). Wallets with heavy use are flagged `f_structural`.
 2. Recompute `registry_base_rates.csv` so it reports post-structural robust-directional base
    rates accurately (rather than mixing structural wallets into the robust rate).
 3. For dossier wallets (activity cached): share of classified long-shot positions whose
    actual BUY fills have VWAP <= 0.27 and cover >= 50% of the imputed cost, and the PnL
    carried by verified positions only.
Output: stage2_polymarket/tables/registry_priority_verified.csv,
        stage2_polymarket/tables/registry_base_rates.csv,
        stage2_polymarket/tables/dossier_verification.csv
"""
import argparse, json, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, RAW, PROC, DATA_API, walk, jdump

ap = argparse.ArgumentParser()
ap.add_argument("--max-pages", type=int, default=50)
ap.add_argument("--workers", type=int, default=6)
ap.add_argument("--force", action="store_true", help="Re-query structural activity even if cached")
ap.add_argument("--no-dossiers", action="store_true", help="Skip dossier verification pass")
a = ap.parse_args()

TAB = os.path.join(ROOT, "stage2_polymarket", "tables")
SDIR = os.path.join(RAW, "dossier"); os.makedirs(SDIR, exist_ok=True)
reg = pd.read_csv(os.path.join(TAB, "registry_all.csv"))
pr = pd.read_csv(os.path.join(TAB, "registry_priority.csv"))


def counts(w):
    cache = os.path.join(SDIR, f"{w}_structural.json")
    if not a.force and os.path.exists(cache):
        return json.load(open(cache))
    n_conv = n_split = n_merge = pages = 0
    capped = False
    for rows, tr in walk(DATA_API + "/activity", {"user": w, "type": "CONVERSION,SPLIT,MERGE", "limit": 1000, "start": 1}, a.max_pages):
        pages += 1
        capped |= tr
        for r in rows:
            t = r.get("type")
            if t == "CONVERSION":
                n_conv += 1
            elif t == "SPLIT":
                n_split += 1
            elif t == "MERGE":
                n_merge += 1
    out = dict(wallet=w, n_conversion=n_conv, n_split=n_split, n_merge=n_merge,
               structural_pages=pages, capped=capped)
    jdump(out, cache)
    return out


with ThreadPoolExecutor(a.workers) as ex:
    cn = pd.DataFrame(list(ex.map(counts, pr.wallet)))
pr = pr.merge(cn, on="wallet")
pr["structural_ops_per_100_pos"] = 100 * (pr.n_conversion + pr.n_split) / pr.ls_n
pr["f_structural"] = ((pr.n_conversion + pr.n_split) >= 20) & (pr.structural_ops_per_100_pos >= 5)
pr["robust_directional"] = pr.robust & ~pr.f_structural
pr.to_csv(os.path.join(TAB, "registry_priority_verified.csv"), index=False)
print(
    f"priority={len(pr)} structural={int(pr.f_structural.sum())} "
    f"robust_pre_structural={int(pr.robust.sum())} robust_directional={int(pr.robust_directional.sum())} "
    f"capped={int(pr.capped.sum())}"
)
print(pd.crosstab(pr.size_tier, [pr.robust, pr.f_structural]))

# ---- Recompute registry_base_rates.csv with post-structural robust-directional rates
st_set = set(pr[pr.f_structural].wallet)
rd_set = set(pr[pr.robust_directional].wallet)
reg["f_structural"] = reg.wallet.isin(st_set)
reg["robust_directional"] = reg.wallet.isin(rd_set)
reg["expectancy_ok_directional"] = reg.expectancy_ok & ~reg.f_structural
reg["coh"] = np.where(reg.cohort.str.contains("sample"), "sample (outcome-agnostic)", "seed only (winner boards)")
q = reg[reg.qualifies]
br = q.groupby("coh").agg(
    qualifying=("wallet", "size"),
    median_roi=("ls_roi", "median"),
    share_roi_pos=("ls_roi", lambda x: (x > 0).mean()),
    median_roi_ex_top1=("roi_ex_top1", "median"),
    share_ex_top1_pos=("roi_ex_top1", lambda x: (x > 0).mean()),
    share_expectancy_ok=("expectancy_ok", "mean"),
    share_expectancy_ok_directional=("expectancy_ok_directional", "mean"),
    n_robust_pre_structural=("robust", "sum"),
    share_robust_pre_structural=("robust", "mean"),
    n_structural_robust=("wallet", lambda s: int((q.loc[s.index, "robust"] & q.loc[s.index, "f_structural"]).sum())),
    n_robust_directional=("robust_directional", "sum"),
    share_robust_directional=("robust_directional", "mean"),
    share_win_z_gt2=("win_z", lambda x: (x > 2).mean()),
    agg_cost=("ls_cost", "sum"),
    agg_pnl=("ls_pnl", "sum"),
)
br["agg_roi"] = br.agg_pnl / br.agg_cost
br.to_csv(os.path.join(TAB, "registry_base_rates.csv"))
print("\n== Post-structural base rates (registry_base_rates.csv)")
print(br.T.round(4))

# ---- Dossier trade-level verification
dm_path = os.path.join(TAB, "dossier_metrics.csv")
if not a.no_dossiers and os.path.exists(dm_path):
    lsp = pd.read_parquet(os.path.join(PROC, "ls_positions.parquet"))
    rows = []
    dm = pd.read_csv(dm_path)
    for w in dm.wallet:
        act_path = os.path.join(RAW, "dossier", w + "_activity.parquet")
        if not os.path.exists(act_path):
            continue
        act = pd.read_parquet(act_path)
        P = lsp[(lsp.wallet == w) & lsp.clean_ls]
        t = act[(act.type == "TRADE") & (act.side == "BUY")].copy()
        t["usd"] = t["size"] * t.price
        g = t.groupby("token_id").agg(usd=("usd", "sum"), sz=("size", "sum"))
        g["vwap"] = g.usd / g.sz
        m = P.set_index("token_id").join(g, how="left")
        if len(act) and act.truncated.any():
            m = m[m.first_entry_at >= act.timestamp.min()]
        ok = (m.vwap <= 0.27) & (m.usd >= 0.5 * m.cost)
        v = m[ok]
        rows.append(dict(
            wallet=w, checked_positions=len(m),
            verified_share=ok.mean() if len(m) else np.nan,
            verified_cost_share=m.cost[ok].sum() / max(m.cost.sum(), 1e-9),
            pnl_all=m.pnl.sum(), pnl_verified=v.pnl.sum(),
            verified_buy_usd=v.usd.sum(),
            verified_roi=v.pnl.sum() / max(v.usd.sum(), 1e-9),
        ))
    v = pd.DataFrame(rows).merge(pr[["wallet", "n_conversion", "n_split", "n_merge", "f_structural"]], on="wallet", how="left")
    v.to_csv(os.path.join(TAB, "dossier_verification.csv"), index=False)
    with pd.option_context("display.width", 220, "display.float_format", "{:.2f}".format):
        print("\n== Dossier verification")
        print(v.assign(wallet=v.wallet.str[:8]).to_string(index=False))
