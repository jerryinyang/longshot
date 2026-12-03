"""Stage 2 / step 9: account-level long-shot characterisation and candidate registry.

Input: data/raw/wallet_positions/*.parquet (full position history per wallet),
       data/raw/wallet_stats/*.json, markets_cat.parquet (category lookup).
For every wallet it deduplicates cross-status (CLOSED/OPEN) position overlaps deterministically,
classifies positions (Tier 1), applies exclusion filters, computes luck-adjusted expectancy,
pre-end vs 0-24h grace-window splits, and size metrics (Tier 2), and writes
  data/processed/ls_positions.parquet   one row per classified long-shot position
  stage2_polymarket/tables/registry_all.csv, registry_priority.csv, registry_base_rates.csv,
  registry_cohort_filters.csv, registry_priority_matrix.csv, registry_grace_window_sensitivity.csv
Definitions are documented in stage2_polymarket/classification_rubric.md.
"""
import glob, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, RAW, PROC

TAB = os.path.join(ROOT, "stage2_polymarket", "tables"); os.makedirs(TAB, exist_ok=True)
LS_MAX, DUST = 0.25, 10.0
rng = np.random.default_rng(3)
mk = pd.read_parquet(os.path.join(PROC, "markets_cat.parquet"), columns=["condition_id", "category", "closed_time_ts", "start_date_ts", "volume"]).drop_duplicates("condition_id").set_index("condition_id")
cohort = {}
for name in ("candidates_seed", "candidates_sample"):
    p_path = os.path.join(PROC, name + ".txt")
    if os.path.exists(p_path):
        for w in open(p_path):
            cohort.setdefault(w.strip().lower(), []).append(name.split("_")[1])

frames = []
for f in sorted(glob.glob(os.path.join(RAW, "wallet_positions", "*.parquet"))):
    d = pd.read_parquet(f)
    if len(d):
        frames.append(d)
p = pd.concat(frames, ignore_index=True)

# Deduplicate across (CLOSED, OPEN/REDEEMABLE) status overlaps: prioritize CLOSED deterministically
# BEFORE computing condition-level costs, two-sided flags, PnL, ROI, and robust flags.
n_raw_rows = len(p)
p["_status_ord"] = np.where(p.status == "CLOSED", 0, 1)
p = p.sort_values(["queried_wallet", "proxy_wallet", "token_id", "_status_ord"], kind="stable")
p = p.drop_duplicates(["queried_wallet", "proxy_wallet", "token_id"], keep="first").drop(columns=["_status_ord"]).reset_index(drop=True)
assert not p.duplicated(["queried_wallet", "proxy_wallet", "token_id"]).any(), "Duplicate token rows remain after dedup!"
print(f"position dedup: {n_raw_rows:,} -> {len(p):,} rows ({n_raw_rows - len(p):,} cross-status/exact duplicates dropped)")

p["wallet"] = p.queried_wallet
p["cost"] = p.avg_price * p.total_size
p["resolved"] = p.current_price.isin([0.0, 1.0]) & ((p.status == "CLOSED") | p.redeemable.fillna(False).astype(bool))
p["won"] = (p.current_price == 1.0).astype(int)
p["pnl"] = p.total_pnl
p["hold_pnl"] = p.total_size * (p.won - p.avg_price)          # counterfactual: hold everything to resolution
p["recovered"] = p.pnl + p.cost                                 # cash got back (sales + redemption)
p = p.join(mk, on="condition_id")
# Markets outside the Gamma universe pulled in step 1 (older or < $10k volume): keyword fallback on slug/title.
KW = [("crypto_updown", r"up-or-down|updown"), ("weather", r"temperature|weather|rainfall|snow|hurricane"),
      ("esports", r"^(cs2|lol|dota|val|csgo)-|counter-strike|league-of-legends|valorant|dota"),
      ("sports", r"^(nba|nfl|mlb|nhl|cfb|cbb|cwbb|atp|wta|itf|epl|ucl|uel|mls|ufc|f1|ncaa|lal|bun|sea|fl1|wnba|kbo|npb|ipl|fif)-|-vs-| vs\.? |premier-league|super-bowl|world-cup|champions-league|grand-prix|world-series|stanley-cup|-win-the-20\d\d-(nba|nfl|mlb|nhl)|masters|wimbledon|open-winner|heisman|mvp"),
      ("crypto_other", r"bitcoin|btc|ethereum|eth-|solana|xrp|doge|crypto|token|airdrop|fdv|market-cap|binance|coinbase|microstrategy|stablecoin|memecoin|pump"),
      ("elections", r"election|primary|nominee|nomination|mayor|governor|senate|parliament|presiden.*(win|202)|electoral|ballot|popular-vote|runoff"),
      ("geopolitics", r"ceasefire|war|strike|invade|israel|iran|russia|ukraine|china|taiwan|gaza|hamas|nato|military|nuclear|venezuela|maduro|putin|zelensky|khamenei|houthi|syria|korea"),
      ("politics", r"trump|biden|congress|cabinet|white-house|supreme-court|impeach|shutdown|tariff|executive-order|pardon|resign|speaker|doge-|musk.*(doge|government)|epstein|fbi|doj|approval"),
      ("finance_econ", r"fed-|fed |interest-rate|rate-cut|inflation|cpi|gdp|unemployment|recession|s-p-500|sp500|nasdaq|stock|earnings|ipo|close-above|gold|oil|treasury|jobs-report|largest-company"),
      ("tech", r"openai|gpt|gemini|grok|llm|ai-model|apple|google|tesla|spacex|starship|nvidia|microsoft|meta-|deepseek|chatgpt|tiktok|app-store"),
      ("culture", r"oscar|grammy|emmy|box-office|movie|album|song|spotify|billboard|netflix|youtube|mrbeast|tweet|say-|mention|taylor-swift|kanye|time-person|rotten|eurovision|gta")]
txt = (p.slug.fillna("") + " " + p.event_slug.fillna("")).str.lower()
kw = pd.Series("other_unmapped", index=p.index)
for name, rx in reversed(KW):
    kw = kw.mask(txt.str.contains(rx, regex=True), name)
p["cat_source"] = np.where(p.category.notna(), "gamma_tags", "keyword")
p["category"] = p.category.fillna(kw)
p["end_ts"] = (pd.to_datetime(p.end_date, errors="coerce") - pd.Timestamp("1970-01-01")) / pd.Timedelta(seconds=1)
p["ev"] = p.event_id.astype(str).where(p.event_id.notna() & (p.event_id.astype(str) != "0") & (p.event_id.astype(str) != ""), p.condition_id)

# ---- Tier-1 filters at position level
g = p.groupby(["wallet", "condition_id"])
p["n_tokens_cond"] = g.token_id.transform("nunique")
p["cond_cost"] = g.cost.transform("sum")
p["opp_cost"] = p.cond_cost - p.cost
p["f_two_sided"] = (p.n_tokens_cond > 1) & (p.opp_cost >= 0.5 * p.cost)        # holds the complement in size: MM / hedge / set-arb
ge = p[p.negative_risk.fillna(False).astype(bool)].groupby(["wallet", "ev", "outcome_index"])
nr = ge.agg(nr_legs=("condition_id", "nunique"), nr_sum_px=("avg_price", "sum"), nr_cv=("total_size", lambda s: s.std(ddof=0) / s.mean() if s.mean() > 0 else np.nan)).reset_index()
p = p.merge(nr, on=["wallet", "ev", "outcome_index"], how="left")
p["f_bundle"] = (p.nr_legs >= 3) & (p.nr_cv < 0.25) & ((p.nr_sum_px >= 0.85) | (p.outcome_index == 1))  # equal-size sibling legs: full-set / conversion arb
p["f_post_end"] = p.end_ts.notna() & (p.first_entry_at > (p.end_ts + 86400))                            # first entry >24h after scheduled end date
p["f_grace_0_24h"] = p.end_ts.notna() & (p.first_entry_at > p.end_ts) & (p.first_entry_at <= (p.end_ts + 86400))  # 0-24h post-end grace window
p["f_last_min"] = (p.closed_time_ts - p.first_entry_at).between(-1e12, 3600) & p.closed_time_ts.notna() & (p.closed_time_ts > 0)
p["f_dust"] = p.cost < DUST
p["is_ls"] = (p.avg_price > 0) & (p.avg_price <= LS_MAX)
p["band"] = pd.cut(p.avg_price, [0, .05, .15, .25], labels=["ultra", "core", "near"]).astype(str)
tol = 0.05 * p.cost.clip(lower=1)
p["exit_mode"] = np.select(
    [~p.resolved, (p.pnl - p.hold_pnl).abs() <= tol, (p.won == 0) & (p.recovered >= p.cost), (p.won == 0) & (p.recovered > tol),
     (p.won == 1) & (p.pnl < p.hold_pnl - tol)],
    ["open", "hold_to_resolution", "swing_profit_exit", "partial_exit_loser", "early_exit_winner"], "other")
p["clean_ls"] = p.is_ls & p.resolved & ~(p.f_dust | p.f_two_sided | p.f_bundle | p.f_post_end)
p.loc[p.is_ls & ~p.f_dust].to_parquet(os.path.join(PROC, "ls_positions.parquet"))


def boot_roi(ev_pnl, ev_cost, n=1000):
    k = len(ev_pnl)
    if k < 5:
        return np.nan, np.nan, np.nan
    idx = rng.integers(0, k, (n, k))
    r = ev_pnl[idx].sum(1) / ev_cost[idx].sum(1)
    return np.percentile(r, 5), np.percentile(r, 95), (r > 0).mean()


rows = []
for w, d in p.groupby("wallet"):
    st = {}
    sp = os.path.join(RAW, "wallet_stats", w + ".json")
    if os.path.exists(sp):
        st = (json.load(open(sp)) or {})
    ap = st.get("all_time_pnl") or {}
    res = d[d.resolved & ~d.f_dust]
    ls_all = d[d.is_ls & d.resolved & ~d.f_dust]
    c = d[d.clean_ls]
    row = dict(wallet=w, cohort="+".join(sorted(set(cohort.get(w, ["?"])))), truncated=bool(d.trunc_closed.any() or d.trunc_open.any()),
               n_pos=len(d), all_cost=res.cost.sum(), all_pnl=res.pnl.sum(),
               ls_raw_n=len(ls_all), ls_raw_cost=ls_all.cost.sum(), ls_raw_pnl=ls_all.pnl.sum(),
               excl_two_sided=ls_all.f_two_sided.mean() if len(ls_all) else np.nan, excl_bundle=ls_all.f_bundle.mean() if len(ls_all) else np.nan,
               excl_post_end=ls_all.f_post_end.mean() if len(ls_all) else np.nan,
               two_sided_share_all=(res.n_tokens_cond > 1).mean() if len(res) else np.nan,
               profile_pnl=ap.get("realized_pnl"), profile_vol_usdc=ap.get("volume_usdc"), fills=ap.get("trade_count"),
               maker_rebate=ap.get("maker_rebate"), reward_income=ap.get("reward_income"), markets_traded=st.get("trades"))
    if len(c):
        e = c.groupby("ev").agg(cost=("cost", "sum"), pnl=("pnl", "sum"), won=("won", "max"), t=("first_entry_at", "min"))
        e = e.sort_values("pnl", ascending=False)
        lo, hi, ppos = boot_roi(e.pnl.values, e.cost.values)
        one = c.sort_values("cost", ascending=False).drop_duplicates("condition_id")
        exp_w, var_w = one.avg_price.sum(), (one.avg_price * (1 - one.avg_price)).sum()
        q = pd.to_datetime(e.t, unit="s").dt.to_period("Q")
        qp = e.groupby(q).pnl.sum()
        hold = c[c.exit_mode == "hold_to_resolution"]
        nh = c[c.exit_mode != "hold_to_resolution"]
        pre_end = c[~c.f_grace_0_24h]
        grace = c[c.f_grace_0_24h]
        row.update(ls_n=len(c), ls_events=len(e), ls_cost=c.cost.sum(), ls_pnl=c.pnl.sum(), ls_roi=c.pnl.sum() / c.cost.sum(),
                   roi_ex_top1=e.pnl.iloc[1:].sum() / e.cost.iloc[1:].sum() if len(e) > 1 else np.nan,
                   roi_ex_top3=e.pnl.iloc[3:].sum() / e.cost.iloc[3:].sum() if len(e) > 3 else np.nan,
                   roi_ci5=lo, roi_ci95=hi, p_roi_pos=ppos, top_event_pnl_share=e.pnl.iloc[0] / max(e.pnl[e.pnl > 0].sum(), 1e-9),
                   ev_hit=(e.pnl > 0).mean(), wins=int(one.won.sum()), exp_wins=exp_w, win_z=(one.won.sum() - exp_w) / np.sqrt(var_w) if var_w > 0 else np.nan,
                   mean_px=c.cost.sum() / c.total_size.sum(), med_stake=c.cost.median(), max_stake=c.cost.max(),
                   hold_share=(c.exit_mode == "hold_to_resolution").mean(), hold_roi=hold.pnl.sum() / hold.cost.sum() if len(hold) else np.nan,
                   active_exit_roi=nh.pnl.sum() / nh.cost.sum() if len(nh) else np.nan,
                   active_vs_hold_pnl=(nh.pnl - nh.hold_pnl).sum(), swing_share=(c.exit_mode == "swing_profit_exit").mean(),
                   quarters=len(qp), quarters_pos=(qp > 0).mean(), ls_focus=c.cost.sum() / max(res.cost.sum(), 1e-9),
                   ultra_share=(c.band == "ultra").mean(), neg_risk_share=c.negative_risk.fillna(False).astype(bool).mean(),
                   yes_share=(c.outcome.astype(str).str.lower() == "yes").mean(), no_share=(c.outcome.astype(str).str.lower() == "no").mean(),
                   top_cat=c.groupby("category").cost.sum().idxmax(), top_cat_share=c.groupby("category").cost.sum().max() / c.cost.sum(),
                   last_min_share=c.f_last_min.mean(), first=int(c.first_entry_at.min()), last=int(c.first_entry_at.max()),
                   grace_0_24h_pos_share=float(c.f_grace_0_24h.mean()),
                   grace_0_24h_cost=float(grace.cost.sum()),
                   grace_0_24h_cost_share=float(grace.cost.sum() / max(c.cost.sum(), 1e-9)),
                   grace_0_24h_pnl=float(grace.pnl.sum()),
                   grace_0_24h_roi=float(grace.pnl.sum() / grace.cost.sum()) if len(grace) and grace.cost.sum() > 0 else np.nan,
                   pre_end_ls_n=int(len(pre_end)),
                   pre_end_ls_events=int(pre_end.ev.nunique()) if len(pre_end) else 0,
                   pre_end_ls_cost=float(pre_end.cost.sum()),
                   pre_end_ls_pnl=float(pre_end.pnl.sum()),
                   pre_end_ls_roi=float(pre_end.pnl.sum() / pre_end.cost.sum()) if len(pre_end) and pre_end.cost.sum() > 0 else np.nan)
    rows.append(row)
r = pd.DataFrame(rows)
tot = (r.maker_rebate.fillna(0) + r.reward_income.fillna(0))
ppnl_abs = r.profile_pnl.fillna(0).abs().clip(lower=1000)
mkts_tr = r.markets_traded.fillna(1).clip(lower=1)
r["f_market_maker"] = (r.two_sided_share_all.fillna(0) > 0.30) | (tot > 0.25 * ppnl_abs) | ((r.fills.fillna(0) / mkts_tr) > 150)
r["qualifies"] = (r.ls_events >= 20) & (r.ls_cost >= 2000) & (r.ls_focus >= 0.10) & ~r.f_market_maker & ~r.truncated
r["expectancy_ok"] = (r.roi_ex_top1 > 0) & (r.p_roi_pos >= 0.80)
r["robust"] = r.expectancy_ok & (r.roi_ex_top3 > 0) & (r.quarters >= 3) & (r.quarters_pos >= 0.5)
r["size_tier"] = pd.cut(r.ls_cost, [0, 2e4, 2e5, 1e12], labels=["S (<$20k)", "M ($20k-200k)", "L (>$200k)"]).astype(str)
r.to_csv(os.path.join(TAB, "registry_all.csv"), index=False)
pr = r[r.qualifies & r.expectancy_ok].sort_values(["robust", "ls_pnl"], ascending=False)
pr.to_csv(os.path.join(TAB, "registry_priority.csv"), index=False)
print("wallets", len(r), "qualify", int(r.qualifies.sum()), "expectancy_ok", len(pr), "robust", int(pr.robust.sum()), "| MM-flagged", int(r.f_market_maker.sum()), "truncated", int(r.truncated.sum()))

# Pre-structural base rates (step 13 overwrites registry_base_rates.csv with post-structural columns added)
r["coh"] = np.where(r.cohort.str.contains("sample"), "sample (outcome-agnostic)", "seed only (winner boards)")
q = r[r.qualifies]
br = q.groupby("coh").agg(qualifying=("wallet", "size"), median_roi=("ls_roi", "median"), share_roi_pos=("ls_roi", lambda x: (x > 0).mean()),
                          median_roi_ex_top1=("roi_ex_top1", "median"), share_ex_top1_pos=("roi_ex_top1", lambda x: (x > 0).mean()),
                          share_expectancy_ok=("expectancy_ok", "mean"), share_robust_pre_structural=("robust", "mean"),
                          share_win_z_gt2=("win_z", lambda x: (x > 2).mean()),
                          agg_cost=("ls_cost", "sum"), agg_pnl=("ls_pnl", "sum"))
br["agg_roi"] = br.agg_pnl / br.agg_cost
br.to_csv(os.path.join(TAB, "registry_base_rates.csv")); print(br.T.round(3))

al = r.groupby("coh").agg(wallets=("wallet", "size"), mm_flag=("f_market_maker", "mean"), truncated=("truncated", "mean"), qualifies=("qualifies", "mean"),
                          med_excl_two_sided=("excl_two_sided", "median"), med_excl_bundle=("excl_bundle", "median"), med_excl_post_end=("excl_post_end", "median"))
al.to_csv(os.path.join(TAB, "registry_cohort_filters.csv")); print(al.T.round(3))

# Grace-window (+0 to +24h after scheduled end_date) sensitivity summary
gw_rows = []
for lbl, sub in [("all_qualifying", q), ("sample_qualifying", q[q.coh.str.startswith("sample")]), ("robust_pre_structural", q[q.robust])]:
    gw_rows.append(dict(
        group=lbl, wallets=len(sub),
        total_ls_cost=sub.ls_cost.sum(), total_ls_pnl=sub.ls_pnl.sum(), total_roi=sub.ls_pnl.sum() / max(sub.ls_cost.sum(), 1e-9),
        pre_end_cost=sub.pre_end_ls_cost.sum(), pre_end_pnl=sub.pre_end_ls_pnl.sum(), pre_end_roi=sub.pre_end_ls_pnl.sum() / max(sub.pre_end_ls_cost.sum(), 1e-9),
        grace_cost=sub.grace_0_24h_cost.sum(), grace_pnl=sub.grace_0_24h_pnl.sum(), grace_roi=sub.grace_0_24h_pnl.sum() / max(sub.grace_0_24h_cost.sum(), 1e-9),
        grace_cost_share=sub.grace_0_24h_cost.sum() / max(sub.ls_cost.sum(), 1e-9),
        med_grace_pos_share=sub.grace_0_24h_pos_share.median(),
    ))
pd.DataFrame(gw_rows).to_csv(os.path.join(TAB, "registry_grace_window_sensitivity.csv"), index=False)

pm = pr.assign(n=1).pivot_table(index="top_cat", columns="size_tier", values="n", aggfunc="sum", fill_value=0)
pm.to_csv(os.path.join(TAB, "registry_priority_matrix.csv")); print(pm)
print(pd.crosstab(pr.size_tier, pr.robust))
with pd.option_context("display.width", 260, "display.float_format", "{:.2f}".format):
    print(pr[["wallet", "cohort", "ls_events", "ls_cost", "ls_pnl", "ls_roi", "roi_ex_top1", "roi_ex_top3", "p_roi_pos", "win_z", "mean_px", "hold_share", "top_cat", "top_cat_share", "robust"]].head(40).to_string(index=False))
