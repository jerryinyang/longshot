"""Stage 2 / step 12: reverse-engineering deep dives on prioritised wallets.

Selection:
  * Top NTOP robust-directional wallets by long-shot PnL overall
  * Top NPER robust-directional wallets per dominant category
  * Top NSTRUCT structural-flagged robust wallets (to document Archetype A10)
Per wallet pulls (cached under data/raw/dossier/):
  * full activity feed (trades, splits, merges, conversions, redeems, rewards), up to MAXP pages
  * taker-side trade feed (to infer maker vs taker on each fill), up to MAXP pages, preserving truncation flag
  * 3-hour price window around a random sample of first long-shot entries (context + CLV)
Computes behavioural fingerprints (with fee-tolerant maker/taker join and exit-adjusted
peak concurrent capital) and writes:
  stage2_polymarket/tables/dossier_metrics.csv, stage2_polymarket/dossiers/<wallet>.md
Removes any stale/orphan dossier .md files not in the current selection.
"""
import argparse, glob, json, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, RAW, PROC, DATA_API, walk, get_json

ap = argparse.ArgumentParser()
ap.add_argument("--max-pages", type=int, default=120)
ap.add_argument("--refetch-truncated", action="store_true", help="Re-pull cached dossier feeds that hit an earlier page cap or lack taker truncation metadata")
a_args = ap.parse_args()

TAB = os.path.join(ROOT, "stage2_polymarket", "tables")
DOS = os.path.join(ROOT, "stage2_polymarket", "dossiers"); os.makedirs(DOS, exist_ok=True)
DR = os.path.join(RAW, "dossier"); os.makedirs(DR, exist_ok=True)
NTOP, NPER, NSTRUCT, MAXP, NPX = 10, 2, 4, a_args.max_pages, 40

reg = pd.read_csv(os.path.join(TAB, "registry_all.csv"))
pv_path = os.path.join(TAB, "registry_priority_verified.csv")
if os.path.exists(pv_path):
    pv = pd.read_csv(pv_path)
    rob_dir = pv[pv.robust_directional].sort_values("ls_pnl", ascending=False)
    sel = list(rob_dir.head(NTOP).wallet)
    # Include all L-tier (>$200k) robust directional accounts (including newly uncensored high-scale accounts)
    sel += [w for w in rob_dir[rob_dir.ls_cost >= 200000].wallet if w not in sel]
    for c, g in rob_dir.groupby("top_cat"):
        sel += [w for w in g.wallet if w not in sel][:NPER]
    # Also include any newly uncensored robust directional accounts for complete uncensoring audit
    unc_path = os.path.join(PROC, "truncated_non_mm.txt")
    if os.path.exists(unc_path):
        unc_set = {l.strip().lower() for l in open(unc_path) if l.strip()}
        sel += [w for w in rob_dir[rob_dir.wallet.isin(unc_set)].wallet if w not in sel]
    rob_str = pv[pv.robust & pv.f_structural].sort_values("ls_pnl", ascending=False)
    sel += [w for w in rob_str.head(NSTRUCT).wallet if w not in sel]
else:
    rob = reg[reg.qualifies & reg.robust].sort_values("ls_pnl", ascending=False)
    sel = list(rob.head(NTOP).wallet)
    for c, g in rob.groupby("top_cat"):
        sel += [w for w in g.wallet if w not in sel][:NPER]
sel = list(dict.fromkeys(sel))
print("dossier wallets:", len(sel))

lsp = pd.read_parquet(os.path.join(PROC, "ls_positions.parquet"))
mk = pd.read_parquet(os.path.join(PROC, "markets_cat.parquet"), columns=["condition_id", "start_date_ts", "end_date_ts", "closed_time_ts"]).drop_duplicates("condition_id").set_index("condition_id")
ACOLS = ["proxy_wallet", "timestamp", "condition_id", "type", "size", "usdc_size", "transaction_hash", "price", "token_id", "side", "outcome_index", "title", "slug", "event_slug", "outcome"]
TCOLS = ["transaction_hash", "token_id", "side", "size", "price", "timestamp"]


def needs_refetch_act(path):
    if not os.path.exists(path):
        return True
    if a_args.refetch_truncated:
        d = pd.read_parquet(path, columns=["truncated"])
        return bool(len(d) and d.truncated.any() and len(d) < MAXP * 1000)
    return False


def needs_refetch_tk(path):
    if not os.path.exists(path):
        return True
    if a_args.refetch_truncated:
        d = pd.read_parquet(path)
        if "truncated" not in d.columns:
            return len(d) >= 39000
        return bool(len(d) and d.truncated.any() and len(d) < MAXP * 1000)
    return False


def pull(w):
    fa, ft = os.path.join(DR, w + "_activity.parquet"), os.path.join(DR, w + "_taker.parquet")
    if needs_refetch_act(fa):
        fr, tr = [], False
        for rows, t in walk(DATA_API + "/activity", {"user": w, "limit": 1000, "start": 1}, MAXP):
            tr |= t
            if rows:
                fr.append(pd.DataFrame(rows).reindex(columns=ACOLS))
        d = pd.concat(fr, ignore_index=True) if fr else pd.DataFrame(columns=ACOLS)
        d["truncated"] = tr
        d.to_parquet(fa + ".tmp"); os.replace(fa + ".tmp", fa)
        if tr:
            print(f"  WARN activity truncated for {w[:10]} at {len(d)} rows (MAXP={MAXP})", flush=True)
    if needs_refetch_tk(ft):
        fr, tr = [], False
        for rows, t in walk(DATA_API + "/trades", {"user": w, "limit": 1000, "start": 1, "taker_only": "true"}, MAXP):
            tr |= t
            if rows:
                fr.append(pd.DataFrame(rows).reindex(columns=TCOLS))
        d = pd.concat(fr, ignore_index=True) if fr else pd.DataFrame(columns=TCOLS)
        d["truncated"] = tr
        d.to_parquet(ft + ".tmp"); os.replace(ft + ".tmp", ft)
        if tr:
            print(f"  WARN taker feed truncated for {w[:10]} at {len(d)} rows (MAXP={MAXP})", flush=True)
    return w


def match_taker_rows(tr_df, tk_df):
    """Match activity TRADE rows against /trades?taker_only=true robustly.

    The taker feed reports net-of-fee share sizes on fee-bearing markets, so exact matching
    on `size` drops genuine taker fills. We match on (transaction_hash, token_id, side, round(price, 6))
    and, when a group has more activity rows than taker rows, greedily pair by nearest size.
    """
    is_tk = np.zeros(len(tr_df), dtype=bool)
    if tr_df.empty or tk_df.empty:
        return is_tk
    tr_key = list(zip(tr_df.transaction_hash.values, tr_df.token_id.values, tr_df.side.values, np.round(tr_df.price.values, 6)))
    tk_key = list(zip(tk_df.transaction_hash.values, tk_df.token_id.values, tk_df.side.values, np.round(tk_df.price.values, 6)))
    tk_sizes = {}
    for k, sz in zip(tk_key, tk_df["size"].values):
        tk_sizes.setdefault(k, []).append(float(sz))
    tr_idx = {}
    for i, k in enumerate(tr_key):
        if k in tk_sizes:
            tr_idx.setdefault(k, []).append(i)
    tr_sz_vals = tr_df["size"].values
    for k, idxs in tr_idx.items():
        tszs = tk_sizes[k]
        if len(idxs) <= len(tszs):
            for i in idxs:
                is_tk[i] = True
        else:
            # Greedy nearest-size match inside the same (tx, token, side, price) bucket
            avail = list(idxs)
            for tsz in sorted(tszs, reverse=True):
                best_i = min(avail, key=lambda i: abs(float(tr_sz_vals[i]) - tsz))
                is_tk[best_i] = True
                avail.remove(best_i)
    return is_tk


def px_window(args):
    w, tok, t = args
    f = os.path.join(DR, f"px_{tok[-18:]}_{int(t)}.json")
    if os.path.exists(f):
        return json.load(open(f))
    try:
        j = get_json(DATA_API + "/prices-history", {"token_id": tok, "start": int(t - 2 * 86400), "end": int(t + 8 * 86400), "bucket_seconds": 10800}, tries=4)
        pts = [(x["timestamp"], x["price"], x.get("resolution_seconds", 1)) for x in (j.get("data") or [])]
    except Exception:
        pts = []
    json.dump(pts, open(f, "w"))
    return pts


with ThreadPoolExecutor(6) as ex:
    list(ex.map(pull, sel))
print("activity & taker feeds pulled", flush=True)

rows = []
for w in sel:
    a = pd.read_parquet(os.path.join(DR, w + "_activity.parquet"))
    tk = pd.read_parquet(os.path.join(DR, w + "_taker.parquet"))
    R = reg[reg.wallet == w].iloc[0]
    P = lsp[(lsp.wallet == w) & lsp.clean_ls].copy()
    act_trunc = bool(a.truncated.any()) if (len(a) and "truncated" in a.columns) else False
    tk_trunc = bool(tk.truncated.any()) if (len(tk) and "truncated" in tk.columns) else (len(tk) >= 40000)

    tr = a[a.type == "TRADE"].copy()
    tr["is_taker"] = match_taker_rows(tr, tk)
    tr["usd"] = tr["size"] * tr.price
    clean_tok = set(P.token_id)
    b = tr[(tr.side == "BUY") & (tr.price <= 0.25) & tr.token_id.isin(clean_tok)].copy()
    s = tr[(tr.side == "SELL") & tr.token_id.isin(clean_tok)].copy()

    # If the taker feed is truncated at a later timestamp than activity, evaluate maker_share
    # strictly over the overlapping window where both feeds are complete.
    b_mk = b
    if tk_trunc and len(tk):
        b_mk = b[b.timestamp >= tk.timestamp.min()]

    o = dict(
        wallet=w,
        activity_rows=len(a),
        activity_truncated=act_trunc,
        taker_rows=len(tk),
        taker_truncated=tk_trunc,
        n_ls_buy_fills=len(b),
        ls_buy_usd=float(b.usd.sum()),
        maker_share_usd=float(1 - b_mk.usd[b_mk.is_taker].sum() / max(b_mk.usd.sum(), 1e-9)) if len(b_mk) else np.nan,
    )
    for t_ in ("SPLIT", "MERGE", "CONVERSION", "REDEEM", "REWARD", "MAKER_REBATE", "YIELD"):
        x = a[a.type == t_]
        o["n_" + t_.lower()] = len(x); o["usd_" + t_.lower()] = float(x.usdc_size.fillna(0).sum())
    if len(b):
        g = b.groupby("token_id")
        pos = g.agg(first=("timestamp", "min"), last=("timestamp", "max"), fills=("usd", "size"), usd=("usd", "sum"), sz=("size", "sum"),
                    npx=("price", "nunique"), pmin=("price", "min"), pmax=("price", "max"), cid=("condition_id", "first"),
                    ev=("event_slug", "first"), txs=("transaction_hash", "nunique")).reset_index()
        pos["vwap"] = pos.usd / pos.sz
        pos = pos.join(mk, on="cid")
        end = pos.end_date_ts.where(pos.end_date_ts > 0)
        end = end.fillna(pos.token_id.map(P.drop_duplicates("token_id").set_index("token_id").end_ts))
        pos["h_to_end"] = (end - pos["first"]) / 3600
        pos["age_d"] = np.where(pos.start_date_ts > 0, (pos["first"] - pos.start_date_ts) / 86400, np.nan)
        sg = s.groupby("token_id").agg(s_usd=("usd", "sum"), s_sz=("size", "sum"), s_first=("timestamp", "min"), s_last=("timestamp", "max"))
        pos = pos.join(sg, on="token_id")
        pos["sold_frac"] = (pos.s_sz / pos.sz).clip(upper=1).fillna(0)
        pos["sell_mult"] = (pos.s_usd / pos.s_sz) / pos.vwap
        pos["hold_h_to_first_sell"] = (pos.s_first - pos["first"]) / 3600
        q = lambda x, p_: float(np.nanquantile(x, p_)) if np.isfinite(x).any() else np.nan
        slope = np.polyfit(np.log(pos.vwap.clip(lower=1e-4)), np.log(pos.usd.clip(lower=0.01)), 1)[0] if len(pos) >= 10 else np.nan
        o.update(
            positions=len(pos), fills_per_pos_med=pos.fills.median(), tx_per_pos_med=pos.txs.median(),
            laddered_share=((pos.txs >= 3) & (pos.npx >= 2)).mean(), ladder_px_range_med=(pos.pmax / pos.pmin.clip(lower=1e-4)).median(),
            accum_span_h_med=((pos["last"] - pos["first"]) / 3600).median(),
            stake_p25=q(pos.usd, .25), stake_med=q(pos.usd, .5), stake_p90=q(pos.usd, .9), stake_max=pos.usd.max(),
            stake_price_loglog_slope=slope, vwap_med=pos.vwap.median(),
            h_to_end_p10=q(pos.h_to_end, .1), h_to_end_med=q(pos.h_to_end, .5), h_to_end_p90=q(pos.h_to_end, .9),
            share_lt24h=(pos.h_to_end < 24).mean(), share_gt30d=(pos.h_to_end > 720).mean(), share_after_end=(pos.h_to_end < 0).mean(),
            age_d_med=q(pos.age_d, .5), share_age_lt1d=(pos.age_d < 1).mean(),
            any_sell_share=(pos.sold_frac > 0.05).mean(), full_exit_share=(pos.sold_frac >= 0.9).mean(),
            sell_mult_med=q(pos.sell_mult, .5), sell_mult_p75=q(pos.sell_mult, .75), h_to_first_sell_med=q(pos.hold_h_to_first_sell, .5),
            pos_per_event_med=pos.groupby("ev").size().median(), pos_per_event_max=pos.groupby("ev").size().max(), n_events=pos.ev.nunique(),
        )

        # Exit-adjusted peak concurrent capital: release sold portion at actual exit timestamp (s_last)
        # and remaining held portion at market close (closed_time_ts, fallback end_ts or last + 30d).
        fallback_close = np.where(pos.closed_time_ts > 0, pos.closed_time_ts,
                                  np.where(np.isfinite(end) & (end > pos["first"]), end, pos["last"] + 30 * 86400))
        pos["fallback_close"] = np.maximum(fallback_close, pos["first"].values)
        # Hold-only benchmark (previous definition) for comparison
        ev_hold = np.concatenate([np.c_[pos["first"].values, pos.usd.values], np.c_[pos["fallback_close"].values, -pos.usd.values]])
        order_h = np.lexsort((ev_hold[:, 1], ev_hold[:, 0]))
        ev_hold = ev_hold[order_h]
        o["peak_concurrent_ls_cost_hold_only"] = float(np.cumsum(ev_hold[:, 1]).max())

        # Exit-adjusted cashflow schedule
        cf_ts, cf_amt = [], []
        for r_ in pos.itertuples():
            t_in = float(r_.first)
            u = float(r_.usd)
            t_close = float(r_.fallback_close)
            sf = float(r_.sold_frac)
            cf_ts.append(t_in); cf_amt.append(u)
            if sf >= 0.90 and pd.notna(r_.s_last) and r_.s_last >= t_in:
                t_exit = min(float(r_.s_last), t_close)
                cf_ts.append(t_exit); cf_amt.append(-u)
            elif sf > 0.05 and pd.notna(r_.s_last) and r_.s_last >= t_in:
                t_exit = min(float(r_.s_last), t_close)
                cf_ts.append(t_exit); cf_amt.append(-u * sf)
                cf_ts.append(t_close); cf_amt.append(-u * (1.0 - sf))
            else:
                cf_ts.append(t_close); cf_amt.append(-u)
        ev_adj = np.c_[np.array(cf_ts), np.array(cf_amt)]
        # Process releases before entries at identical timestamps
        order = np.lexsort((ev_adj[:, 1], ev_adj[:, 0]))
        ev_adj = ev_adj[order]
        o["peak_concurrent_ls_cost"] = float(np.cumsum(ev_adj[:, 1]).max())

        # price context around first entry
        smp = pos.sample(min(NPX, len(pos)), random_state=4)
        with ThreadPoolExecutor(6) as ex:
            wins = list(ex.map(px_window, [(w, r.token_id, r["first"]) for _, r in smp.iterrows()]))
        pre, c24, c7 = [], [], []
        for (_, r), pts in zip(smp.iterrows(), wins):
            if not pts:
                continue
            ts = np.array([x[0] for x in pts]); px = np.array([x[1] for x in pts])
            at = lambda t_: px[np.searchsorted(ts, t_, side="right") - 1] if (ts <= t_).any() else np.nan
            p0, pm24, p24, p7 = r.vwap, at(r["first"] - 86400), at(r["first"] + 86400), at(r["first"] + 7 * 86400)
            pre.append(pm24 / p0 - 1 if pm24 == pm24 and p0 > 0 else np.nan)
            c24.append(p24 / p0 - 1 if p24 == p24 else np.nan); c7.append(p7 / p0 - 1 if p7 == p7 else np.nan)
        pre, c24, c7 = map(np.array, (pre, c24, c7))
        if len(pre):
            o.update(
                px_sampled=len(pre), entry_after_drop_share=float(np.nanmean(pre > 0.25)), entry_after_rise_share=float(np.nanmean(pre < -0.20)),
                entry_quiet_share=float(np.nanmean((pre <= 0.25) & (pre >= -0.20))), no_prior_price_share=float(np.isnan(pre).mean()),
                clv24_mean=float(np.nanmean(c24)), clv24_med=float(np.nanmedian(c24)), clv24_pos_share=float(np.nanmean(c24 > 0)),
                clv7d_mean=float(np.nanmean(c7)), clv7d_med=float(np.nanmedian(c7)), clv7d_pos_share=float(np.nanmean(c7 > 0)),
            )

    catmix = (P.groupby("category").cost.sum() / P.cost.sum()).sort_values(ascending=False).head(4).round(2).to_dict()
    bandmix = (P.groupby("band").cost.sum() / P.cost.sum()).round(2).to_dict()
    sidemix = (P.assign(o=P.outcome.astype(str).str.lower().map(lambda x: x if x in ("yes", "no") else "named")).groupby("o").cost.sum() / P.cost.sum()).round(2).to_dict()
    exitmix = (P.groupby("exit_mode").agg(n=("cost", "size"), cost=("cost", "sum"), pnl=("pnl", "sum"), hold_pnl=("hold_pnl", "sum")))
    exitmix["roi"] = exitmix.pnl / exitmix.cost; exitmix["hold_cf_roi"] = exitmix.hold_pnl / exitmix.cost
    by_cat = P.groupby("category").agg(n=("cost", "size"), cost=("cost", "sum"), pnl=("pnl", "sum")); by_cat["roi"] = by_cat.pnl / by_cat.cost
    by_band = P.groupby("band").agg(n=("cost", "size"), cost=("cost", "sum"), pnl=("pnl", "sum"), hit=("won", "mean"), px=("avg_price", "mean")); by_band["roi"] = by_band.pnl / by_band.cost
    yr = P.assign(q=pd.to_datetime(P.first_entry_at, unit="s").dt.to_period("Q").astype(str)).groupby("q").agg(n=("cost", "size"), cost=("cost", "sum"), pnl=("pnl", "sum"))
    top = P.sort_values("pnl", ascending=False).head(5)[["title", "outcome", "avg_price", "cost", "pnl", "exit_mode", "first_entry_at", "end_date"]]
    worst = P.sort_values("pnl").head(3)[["title", "outcome", "avg_price", "cost", "pnl", "exit_mode", "first_entry_at", "end_date"]]
    o.update(catmix=json.dumps(catmix), bandmix=json.dumps(bandmix), sidemix=json.dumps(sidemix))
    rows.append(o)

    f2 = lambda v: "n/a" if v is None or (isinstance(v, float) and not np.isfinite(v)) else (f"{v:,.2f}" if isinstance(v, (float, np.floating)) else str(v))
    with open(os.path.join(DOS, w + ".md"), "w") as f:
        f.write(f"# Dossier {w}\n\nGenerated by `scripts/12_dossiers.py`. Long-shot = position with average entry price <= 0.25, cost >= $10, after exclusion filters.\n\n")
        f.write("## Registry metrics\n\n| metric | value |\n|---|---|\n")
        for k in ("cohort", "size_tier", "ls_events", "ls_n", "ls_cost", "ls_pnl", "ls_roi", "roi_ex_top1", "roi_ex_top3", "roi_ci5", "roi_ci95", "p_roi_pos", "wins", "exp_wins", "win_z",
                  "ev_hit", "top_event_pnl_share", "mean_px", "med_stake", "max_stake", "hold_share", "hold_roi", "active_exit_roi", "active_vs_hold_pnl", "quarters", "quarters_pos",
                  "ls_focus", "neg_risk_share", "yes_share", "no_share", "last_min_share",
                  "grace_0_24h_pos_share", "grace_0_24h_cost_share", "grace_0_24h_pnl", "pre_end_ls_cost", "pre_end_ls_pnl", "pre_end_ls_roi",
                  "excl_two_sided", "excl_bundle", "excl_post_end", "profile_pnl", "profile_vol_usdc", "maker_rebate", "reward_income"):
            if k in R.index:
                f.write(f"| {k} | {f2(R[k])} |\n")
        f.write("\n## Behavioural fingerprint (activity feed)\n\n| metric | value |\n|---|---|\n")
        for k, v in o.items():
            if k != "wallet":
                f.write(f"| {k} | {f2(v)} |\n")
        for name, t_ in (("Exit modes (realised vs hold-to-resolution counterfactual)", exitmix), ("By category", by_cat.sort_values("cost", ascending=False)), ("By price band", by_band), ("By quarter of first entry", yr)):
            f.write(f"\n## {name}\n\n" + t_.round(3).to_markdown() + "\n")
        for name, t_ in (("Five best long-shot positions", top), ("Three worst", worst)):
            t_ = t_.assign(first_entry=pd.to_datetime(t_.first_entry_at, unit="s").dt.strftime("%Y-%m-%d")).drop(columns="first_entry_at")
            f.write(f"\n## {name}\n\n" + t_.round(3).to_markdown(index=False) + "\n")
    print(w, "done", flush=True)

# Clean up any orphan dossier markdown files not in the current selection
sel_set = set(sel)
for fpath in glob.glob(os.path.join(DOS, "0x*.md")):
    w_id = os.path.splitext(os.path.basename(fpath))[0]
    if w_id not in sel_set:
        os.remove(fpath)
        print("removed orphan dossier:", os.path.basename(fpath))

pd.DataFrame(rows).to_csv(os.path.join(TAB, "dossier_metrics.csv"), index=False)
