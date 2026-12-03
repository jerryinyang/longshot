"""Stage 2.3 — favorite-wallet reverse-engineering: Pre-Resolution Harvesters vs Post-Outcome Settlement-Delay Arbs.

Run (server): python -m longshot.track_a.wallets
Inputs: {DATA}/wallet_positions/<wallet>.parquet (uncensored pulls; `truncated` kept and reported), selection table,
        e4/markets_cat.parquet (authoritative Gamma resolved outcome + scheduled / realised clocks).
Rules enforced:
  5  dedup on (queried_wallet, proxy_wallet, token_id) — `status` is dropped from the key BEFORE any exposure/PnL math;
     outcomes come from Gamma winner_index, never from REDEEM presence.
  4  resolved positions only, winners and losers alike; positions in open / uncatalogued markets are counted and
     reported symmetrically (never "winning exits in, losing holds out").
  8  capital is released at the actual exit / REDEEM time (last_event_at) or, for unredeemed losers, at resolution.
  6  cost = avg_price * total_size (verified against realised PnL identities); accounts holding both outcomes of a
     market (market makers / NegRisk structural converters) are screened and reported separately in base rates.
Archetype of a favorite position (avg entry >= 85c):
  POST  first entry at/after the decision clock (event_finished, else sports gameStart + 3h, else scheduled endDate)
  PRE   first entry strictly before it.
Writes {OUT}/stage2/wallet_registry.csv, wallet_base_rates.csv, wallet_archetypes.csv, wallet_positions_fav.parquet.
"""
from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

from .common import DATA, OUT, lock_split

DAY = 86400
FAV_LO, FAV_HI = 0.85, 0.998


def load_positions() -> pd.DataFrame:
    fr = []
    for f in glob.glob(f"{DATA}/wallet_positions/*.parquet"):
        d = pd.read_parquet(f)
        if len(d):
            d["queried_wallet"] = os.path.basename(f)[:-8]
            fr.append(d)
    p = pd.concat(fr, ignore_index=True)
    n0 = len(p)
    p = p.sort_values("last_event_at").drop_duplicates(["queried_wallet", "proxy_wallet", "token_id"], keep="last")
    print(f"positions rows={n0} after (queried_wallet, proxy_wallet, token_id) dedup={len(p)} (dropped {n0 - len(p)})")
    return p


def peak_concurrent(t_in, t_out, cost) -> float:
    ev = np.r_[np.c_[t_in, cost], np.c_[t_out, -cost]]
    ev = ev[np.lexsort((ev[:, 1], ev[:, 0]))]          # releases before entries at the same timestamp
    return float(np.cumsum(ev[:, 1]).max()) if len(ev) else 0.0


def main():
    sel = pd.read_csv(f"{OUT}/stage2/wallet_selection.csv")
    p = load_positions()
    trunc = p.groupby("queried_wallet").truncated.any()
    for c in ("avg_price", "total_size", "total_cost_usdc", "total_pnl", "realized_pnl", "first_entry_at", "last_event_at"):
        p[c] = pd.to_numeric(p[c], errors="coerce")
    cat = pd.read_parquet("/srv/longshot-data/e4/markets_cat.parquet",
                          columns=["condition_id", "category", "neg_risk", "winner_index", "clean_binary", "end_date_ts", "closed_time_ts",
                                   "game_start_ts", "event_finished_ts", "event_id"])
    p = p.merge(cat, on="condition_id", how="left")
    # Entry cost = avg_price * total_size. The API's total_cost_usdc is NOT entry cost (it is ~0.1% of it where populated);
    # checked on held-to-resolution positions: median pnl / (size * (1 - avg_price)) = 0.997 for winners and
    # pnl / (-avg_price * size) = 1.000 for losers. Positions acquired through NegRisk conversion/split can still carry a
    # distorted avg_price (rule 6) -> two-sided / NegRisk-heavy accounts are screened and reported separately.
    p["cost"] = p.avg_price * p.total_size
    p = p[(p.cost > 0) & np.isfinite(p.avg_price)]
    p["is_fav"] = (p.avg_price >= FAV_LO) & (p.avg_price <= FAV_HI)
    p["resolved"] = p.clean_binary.fillna(False).astype(bool) & (p.closed_time_ts > 0)
    # two-sided screen: share of cost in markets where the wallet holds BOTH outcome tokens
    ns = p.groupby(["queried_wallet", "condition_id"]).outcome_index.transform("nunique")
    p["two_sided"] = ns > 1
    f = p[p.is_fav].copy()
    cover = f.groupby("queried_wallet").apply(lambda x: pd.Series(dict(
        fav_cost_all=x.cost.sum(), fav_cost_resolved=x.cost[x.resolved].sum(), fav_pos_all=len(x), fav_pos_resolved=int(x.resolved.sum()))))
    f = f[f.resolved].copy()
    f["won"] = (f.outcome_index == f.winner_index).astype(int)
    f["pnl_hold"] = f.total_size * f.won - f.cost
    f["pnl"] = f.total_pnl.where(np.isfinite(f.total_pnl), f.pnl_hold)
    dec = np.where(f.event_finished_ts > 0, f.event_finished_ts,
                   np.where(f.category.isin(["sports", "esports"]) & (f.game_start_ts > 0), f.game_start_ts + 3 * 3600, f.end_date_ts))
    dec = np.where(dec > 0, dec, f.closed_time_ts)
    f["decision_ts"] = np.minimum(dec, f.closed_time_ts)
    f["post"] = f.first_entry_at >= f.decision_ts
    early = f.last_event_at < f.closed_time_ts - 3600
    exited = early & (np.abs(f.pnl - f.pnl_hold) > 0.005 * f.cost)
    f["release_ts"] = np.where(exited, f.last_event_at, np.maximum(f.last_event_at, f.closed_time_ts))
    f["exit_mode"] = np.where(exited, np.where(f.pnl / f.cost + f.avg_price >= 0.85, "EARLY_EXIT_>=85c", "EARLY_EXIT_<85c"), "HELD_TO_RESOLUTION")
    lock = np.maximum(f.release_ts - f.first_entry_at, 0) / DAY
    _, pre, _ = lock_split(f.first_entry_at, f.end_date_ts, f.closed_time_ts)
    f["lock_d"] = lock
    f["pre_d"] = np.minimum(pre, lock)
    f["lag_d"] = lock - f.pre_d
    f["capd"] = f.cost * f.lock_d
    f["event"] = f.event_id.fillna(f.condition_id)
    f["q"] = pd.to_datetime(f.release_ts, unit="s").dt.to_period("Q").astype(str)
    f.drop(columns=["truncated"]).to_parquet(f"{OUT}/stage2/wallet_positions_fav.parquet")
    allb = p.groupby("queried_wallet").apply(lambda x: pd.Series(dict(
        cost_all=x.cost.sum(), n_pos_all=len(x), two_sided_cost_share=x.cost[x.two_sided].sum() / x.cost.sum(),
        negrisk_cost_share=x.cost[x.neg_risk.fillna(False).astype(bool)].sum() / max(x.cost[x.neg_risk.notna()].sum(), 1e-9),
        first_ts=x.first_entry_at.min(), last_ts=x.last_event_at.max())))
    rows = []
    for w, g in f.groupby("queried_wallet"):
        peak = peak_concurrent(g.first_entry_at.to_numpy(), g.release_ts.to_numpy(), g.cost.to_numpy())
        yrs = max((g.release_ts.max() - g.first_entry_at.min()) / (365 * DAY), 30 / 365)
        gs = g.sort_values("release_ts")
        eq = gs.pnl.cumsum().to_numpy()
        dd = float((np.maximum.accumulate(np.r_[0.0, eq])[1:] - eq).max())
        qp = g.groupby("q").pnl.sum()
        evp = g.groupby("event").pnl.sum()
        post_cost = g.cost[g.post].sum()
        d = dict(wallet=w, n_fav=len(g), n_events=g.event.nunique(), cost=g.cost.sum(), pnl=g.pnl.sum(), pnl_hold_to_res=g.pnl_hold.sum(),
                 roi=g.pnl.sum() / g.cost.sum(), avg_price=g.cost.sum() / g.total_size.sum(), hit_rate=(g.total_size * g.won).sum() / g.total_size.sum(),
                 n_losses=int((g.won == 0).sum()), worst_loss=float(g.pnl.min()), post_cost_share=post_cost / g.cost.sum(),
                 lock_days=g.capd.sum() / g.cost.sum(), pre_end_days=(g.cost * g.pre_d).sum() / g.cost.sum(), settle_lag_days=(g.cost * g.lag_d).sum() / g.cost.sum(),
                 yield_ann_locked=365 * g.pnl.sum() / g.capd.sum() if g.capd.sum() > 0 else np.nan,
                 peak_concurrent_capital=peak, years_active=yrs, ann_return_on_peak=g.pnl.sum() / peak / yrs if peak > 0 else np.nan,
                 n_quarters=len(qp), pos_quarter_share=float((qp > 0).mean()), max_drawdown_usd=dd, max_dd_over_peak=dd / peak if peak > 0 else np.nan,
                 top_event_pnl_share=float(evp.max() / g.pnl.sum()) if g.pnl.sum() > 0 else np.nan,
                 held_to_res_cost_share=g.cost[g.exit_mode == "HELD_TO_RESOLUTION"].sum() / g.cost.sum(),
                 early_exit_ge85_cost_share=g.cost[g.exit_mode == "EARLY_EXIT_>=85c"].sum() / g.cost.sum(),
                 early_exit_lt85_cost_share=g.cost[g.exit_mode == "EARLY_EXIT_<85c"].sum() / g.cost.sum())
        for lab, x in (("pre", g[~g.post]), ("post", g[g.post])):
            d.update({f"{lab}_n": len(x), f"{lab}_cost": x.cost.sum(), f"{lab}_roi": x.pnl.sum() / x.cost.sum() if len(x) else np.nan,
                      f"{lab}_avg_price": x.cost.sum() / x.total_size.sum() if len(x) else np.nan,
                      f"{lab}_hit": (x.total_size * x.won).sum() / x.total_size.sum() if len(x) else np.nan,
                      f"{lab}_lock_days": x.capd.sum() / x.cost.sum() if len(x) else np.nan,
                      f"{lab}_yield_ann": 365 * x.pnl.sum() / x.capd.sum() if len(x) and x.capd.sum() > 0 else np.nan})
        rows.append(d)
    r = pd.DataFrame(rows).set_index("wallet").join(allb).join(cover).join(trunc.rename("truncated"))
    r = r.join(sel.set_index("wallet")[["cohort", "dom_cat", "maker_share", "seed_cat"]])
    r["fav_focus_all"] = r.fav_cost_all / r.cost_all
    r["resolved_coverage"] = r.fav_cost_resolved / r.fav_cost_all
    r["start_day"] = pd.to_datetime(r.first_ts, unit="s").dt.strftime("%Y-%m-%d")
    r["stop_day"] = pd.to_datetime(r.last_ts, unit="s").dt.strftime("%Y-%m-%d")
    r["operator_cluster_size"] = r.groupby(["start_day", "stop_day"]).cost.transform("size")       # rule 9: synchronized start/stop
    r["screen"] = np.where(r.two_sided_cost_share > 0.30, "TWO_SIDED_MM",
                  np.where(r.fav_focus_all < 0.30, "LOW_FAVORITE_FOCUS",
                  np.where((r.n_events < 10) | (r.cost < 5000), "TOO_FEW", "OK")))
    r["archetype"] = np.where(r.post_cost_share >= 0.6, "POST_OUTCOME_SETTLEMENT_ARB", np.where(r.post_cost_share <= 0.4, "PRE_RESOLUTION_HARVESTER", "MIXED"))
    r["robust"] = (r.screen == "OK") & (r.pnl > 0) & (r.ann_return_on_peak >= 0.10) & (r.pos_quarter_share >= 0.6) & (r.n_quarters >= 3) & (r.max_dd_over_peak <= 0.5)
    r = r.sort_values("ann_return_on_peak", ascending=False)
    r.reset_index().to_csv(f"{OUT}/stage2/wallet_registry.csv", index=False, float_format="%.6g")
    base = []
    for (coh, arch), g in r.groupby(["cohort", "archetype"]):
        for scr, x in (("all", g), ("screen_OK", g[g.screen == "OK"]), ("structural_or_mm", g[g.screen == "TWO_SIDED_MM"])):
            if not len(x):
                continue
            base.append(dict(cohort=coh, archetype=arch, subset=scr, n_wallets=len(x), n_truncated=int(x.truncated.sum()), cost=x.cost.sum(), pnl=x.pnl.sum(),
                             pooled_roi=x.pnl.sum() / x.cost.sum(), share_profitable=float((x.pnl > 0).mean()),
                             share_ann_return_on_peak_ge_10pct=float((x.ann_return_on_peak >= 0.10).mean()), share_robust=float(x.robust.mean()),
                             median_roi=x.roi.median(), median_ann_return_on_peak=x.ann_return_on_peak.median(),
                             median_yield_ann_locked=x.yield_ann_locked.median(), median_peak_capital=x.peak_concurrent_capital.median(),
                             median_lock_days=x.lock_days.median(), median_settle_lag_days=x.settle_lag_days.median(),
                             median_avg_price=x.avg_price.median(), median_hit=x.hit_rate.median(), median_max_dd_over_peak=x.max_dd_over_peak.median()))
    pd.DataFrame(base).to_csv(f"{OUT}/stage2/wallet_base_rates.csv", index=False, float_format="%.6g")
    # position-level archetype economics pooled over screen-OK SAMPLE-cohort wallets (outcome-agnostic cohort)
    ok = set(r.index[(r.screen == "OK") & (r.cohort == "sample")])
    fo = f[f.queried_wallet.isin(ok)]
    arch = []
    edges = [0.85, 0.90, 0.95, 0.98, 0.998001]
    fo = fo.assign(pband=pd.cut(fo.avg_price, edges, labels=["85-90c", "90-95c", "95-98c", "98-99.8c"], right=False).astype(str),
                   timing=np.where(fo.post, "POST_OUTCOME", "PRE_RESOLUTION"))
    for by in (["timing"], ["timing", "pband"], ["timing", "exit_mode"]):
        for k, g in fo.groupby(by):
            k = k if isinstance(k, tuple) else (k,)
            arch.append(dict(by="|".join(by), key="|".join(k), n_pos=len(g), n_wallets=g.queried_wallet.nunique(), n_events=g.event.nunique(), cost=g.cost.sum(),
                             avg_price=g.cost.sum() / g.total_size.sum(), hit_rate=(g.total_size * g.won).sum() / g.total_size.sum(),
                             roi=g.pnl.sum() / g.cost.sum(), roi_hold_to_res=g.pnl_hold.sum() / g.cost.sum(), lock_days=g.capd.sum() / g.cost.sum(),
                             pre_end_days=(g.cost * g.pre_d).sum() / g.cost.sum(), settle_lag_days=(g.cost * g.lag_d).sum() / g.cost.sum(),
                             yield_ann_locked=365 * g.pnl.sum() / g.capd.sum() if g.capd.sum() > 0 else np.nan, n_losses=int((g.won == 0).sum())))
    pd.DataFrame(arch).to_csv(f"{OUT}/stage2/wallet_archetypes.csv", index=False, float_format="%.6g")
    pd.set_option("display.width", 260)
    print("wallets with resolved favorite positions:", len(r), "| truncated:", int(r.truncated.sum()), "| screens:", r.screen.value_counts().to_dict())
    print(pd.DataFrame(base).round(4).to_string(index=False))
    print(pd.DataFrame(arch).round(4).to_string(index=False))
    print(r[r.screen == "OK"].head(25)[["cohort", "archetype", "n_events", "cost", "pnl", "roi", "avg_price", "hit_rate", "lock_days", "peak_concurrent_capital", "years_active",
                                         "ann_return_on_peak", "pos_quarter_share", "max_dd_over_peak", "post_cost_share", "truncated", "robust"]].round(3).to_string())
    print("operator clusters (same start & stop day, >1 wallet):", int((r.operator_cluster_size > 1).sum()))


if __name__ == "__main__":
    main()
