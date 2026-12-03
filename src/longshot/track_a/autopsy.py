"""Stage 2.2 — 90c+ left-tail autopsy: every sampled market where the eventual LOSER was bought at >= 90c.

Run (server): python -m longshot.track_a.autopsy
Writes {OUT}/stage2/autopsy_markets.csv (one row per upset market, features + rule-based class),
       {OUT}/stage2/autopsy_denominators.csv (upset rates by stratum over ALL markets with a >= 90c buy).

The population is defined without reference to the outcome (any market with a BUY fill at >= 90c on either
outcome, same symmetric exclusions as calibration); the outcome is only used afterwards to flag upsets.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .. import poly
from ..http import get_json
from .common import DATA, OUT, market_type

THR = 0.90


def gamma_details(cids: list[str]) -> pd.DataFrame:
    rows = []
    for i in range(0, len(cids), 20):
        for closed in ("true", "false"):
            js = get_json(poly.GAMMA + "/markets", [("condition_ids", c) for c in cids[i:i + 20]] + [("closed", closed), ("limit", 100)],
                          tries=4, timeout=30) or []
            for m in js:
                rows.append(dict(condition_id=m.get("conditionId"), description=m.get("description"),
                                 resolution_source=m.get("resolutionSource"), uma_statuses_live=m.get("umaResolutionStatuses"),
                                 slug=m.get("slug"), outcomes=m.get("outcomes"), group_item_title=m.get("groupItemTitle"),
                                 event_title=((m.get("events") or [{}])[0]).get("title"), uma_bond=m.get("umaBond"),
                                 auto_resolved=m.get("automaticallyResolved"), resolved_by=m.get("resolvedBy")))
    return pd.DataFrame(rows).drop_duplicates("condition_id") if rows else pd.DataFrame(columns=["condition_id"])


def main():
    m = pd.read_parquet(f"{DATA}/markets.parquet")
    t = pd.read_parquet(f"{DATA}/tape.parquet", columns=["mkt", "ts", "price", "size", "oi", "buy", "taker", "wallet"])
    mm = m.set_index("mkt")
    t["win"] = t.mkt.map(mm.winner_index).to_numpy()
    t["closed"] = t.mkt.map(mm.closed_time_ts).to_numpy()
    t["sched"] = t.mkt.map(mm.sched_ts).to_numpy()
    t = t[(t.ts < t.closed) & np.isfinite(t.sched)]              # symmetric exclusions (same as calibration)
    t["usd"] = t.price.astype(float) * t["size"].astype(float)
    hi = t[t.buy & (t.price >= THR - 1e-9) & (t.price <= 0.995 + 1e-9)]
    # ---- denominators: all markets with a >=90c buy (either side)
    g = hi.assign(lost=(hi.oi != hi.win)).groupby("mkt")
    den = pd.DataFrame(dict(usd90=g.usd.sum(), usd90_lost=g.apply(lambda x: x.usd[x.lost].sum()), n90=g.size(),
                            any_lost=g.lost.any()))
    den = den.join(mm[["category", "neg_risk", "tier", "weight"]])
    den["material"] = den.usd90_lost >= 500
    rows = []
    for by in (["category"], ["neg_risk"], ["tier"], []):
        for k, x in (den.groupby(by) if by else [("all", den)]):
            k = k if isinstance(k, tuple) else (k,)
            rows.append(dict(by="|".join(by) or "all", key="|".join(map(str, k)), n_markets_with_90c_buy=len(x),
                             n_upset_any=int(x.any_lost.sum()), n_upset_material_500usd=int(x.material.sum()),
                             upset_rate_any=x.any_lost.mean(), upset_rate_material=x.material.mean(),
                             upset_rate_material_stratum_weighted=float((x.material * x.weight).sum() / x.weight.sum()),
                             usd90=x.usd90.sum(), usd90_on_loser=x.usd90_lost.sum(), loss_share_of_usd90=x.usd90_lost.sum() / x.usd90.sum()))
    pd.DataFrame(rows).to_csv(f"{OUT}/stage2/autopsy_denominators.csv", index=False, float_format="%.6g")
    # ---- one row per upset market
    up = hi[hi.oi != hi.win]
    out = []
    tg = {k: v for k, v in t.groupby("mkt", sort=False)}
    for k, x in up.groupby("mkt", sort=False):
        r = mm.loc[k]
        a = tg[k]
        loser = 1 - int(r.winner_index)
        pl = np.where(a.oi == loser, a.price, 1 - a.price).astype(float)     # implied loser price of every print
        ts = a.ts.to_numpy()
        last90 = int(x.ts.max()); first90 = int(x.ts.min())
        after = ts > last90
        below = after & (pl <= 0.50)
        collapse_h = (ts[below][0] - last90) / 3600 if below.any() else np.nan
        tts_h = (r.sched_ts - x.ts) / 3600
        w = x.usd / x.usd.sum()
        hrs = (x.ts // 3600).nunique()
        # how long had the loser been >= 90c: share of the pre-collapse prints (last 72h before last90) at >= 0.90
        pre = (ts <= last90) & (ts >= last90 - 72 * 3600)
        out.append(dict(
            mkt=k, condition_id=r.condition_id, category=r.category, neg_risk=bool(r.neg_risk), tier=r.tier, question=r.question,
            loser_index=loser, n_fills90=len(x), usd90=x.usd.sum(), n_wallets90=x.wallet.nunique(), max_px=float(x.price.max()),
            usd95=x.usd[x.price >= 0.95].sum(), usd98=x.usd[x.price >= 0.98].sum(), taker_share=float((x.usd * x.taker).sum() / x.usd.sum()),
            hours_with_90c_buys=int(hrs), first90=first90, last90=last90, sched_ts=r.sched_ts, end_date_ts=r.end_date_ts,
            closed_ts=r.closed_time_ts, tts_h_usd_median=float(np.interp(0.5, np.cumsum(w.to_numpy()[np.argsort(tts_h.to_numpy())]), np.sort(tts_h.to_numpy()))),
            share_usd_post_sched=float(x.usd[x.ts >= r.sched_ts].sum() / x.usd.sum()),
            share_usd_last24h_pre_sched=float(x.usd[(x.ts < r.sched_ts) & (x.ts >= r.sched_ts - 86400)].sum() / x.usd.sum()),
            last90_to_sched_h=(r.sched_ts - last90) / 3600, last90_to_close_h=(r.closed_time_ts - last90) / 3600,
            collapse_h=collapse_h, settle_lag_h=(r.closed_time_ts - r.end_date_ts) / 3600 if r.end_date_ts > 0 else np.nan,
            share_prints_ge90_prev72h=float((pl[pre] >= 0.90).mean()) if pre.any() else np.nan,
            n_prints_total=len(a), mkt_volume=r.volume))
    u = pd.DataFrame(out)
    cat = pd.read_parquet("/srv/longshot-data/e4/markets_cat.parquet", columns=["condition_id", "uma_status", "uma_statuses", "tags", "event_title", "group_item_title"])
    u = u.merge(cat, on="condition_id", how="left")
    det = gamma_details(u.condition_id.tolist())
    u = u.merge(det.drop(columns=[c for c in ("event_title", "group_item_title") if c in det.columns]), on="condition_id", how="left")
    u["disputed"] = u.uma_statuses.fillna("").str.contains("disput", case=False) | u.uma_statuses_live.fillna("").astype(str).str.contains("disput", case=False)

    u["mtype"] = [market_type(q, c) for q, c in zip(u.question, u.category)]

    def rule_class(r):
        if r.usd90 < 100 or (r.n_fills90 <= 2 and r.usd90 < 500):
            return "THIN_STALE_PRINT"
        if r.disputed:
            return "ORACLE_DISPUTE"
        post = r.share_usd_post_sched >= 0.5
        if r.mtype == "sports_game":
            return "LIVE_SPORTS_REVERSAL_INPLAY" if post else "SPORTS_PREGAME_UPSET"
        if post:   # bought after the scheduled end / measurement time and still lost: late data, wording or resolution surprise
            return "POST_DEADLINE_RESOLUTION_SURPRISE"
        if r.mtype == "price_path":
            return "PRICE_PATH_REVERSAL"
        if r.mtype in ("measured_count", "vote_margin_bin"):
            return "MEASURED_PROCESS_REVERSAL"
        return "NEWS_EVENT_SHOCK"

    PLAN = {"THIN_STALE_PRINT": "thin_book_stale_print", "ORACLE_DISPUTE": "oracle_dispute_or_ambiguity",
            "POST_DEADLINE_RESOLUTION_SURPRISE": "oracle_dispute_or_ambiguity", "LIVE_SPORTS_REVERSAL_INPLAY": "genuine_live_reversal",
            "SPORTS_PREGAME_UPSET": "genuine_live_reversal", "PRICE_PATH_REVERSAL": "genuine_live_reversal",
            "MEASURED_PROCESS_REVERSAL": "genuine_live_reversal", "NEWS_EVENT_SHOCK": "breaking_news_or_event_shock"}
    u["class_rule"] = u.apply(rule_class, axis=1)
    u["plan_class"] = u.class_rule.map(PLAN)
    # how much of each upset's 90c+ loser dollars would the ex-ante A1 filter (rule C2) still have bought?
    ff = pd.read_parquet(f"{OUT}/stage2/favs_feat.parquet", columns=["mkt", "price", "usd", "won", "category", "tts_h", "lo72", "cumvol_sh"])
    ff = ff[(ff.price >= THR - 1e-9) & (ff.won == 0)]
    c2 = (~ff.category.isin(["weather", "crypto_other", "crypto_updown"])) & (ff.tts_h >= 24) & (ff.lo72 >= 0.85) & (ff.cumvol_sh >= 10_000)
    u = u.merge(ff.usd[c2].groupby(ff.mkt[c2]).sum().rename("usd90_passing_A1_filter").reset_index(), on="mkt", how="left")
    u["usd90_passing_A1_filter"] = u.usd90_passing_A1_filter.fillna(0.0)
    cls = u.groupby(["plan_class", "class_rule"]).agg(n_markets=("usd90", "size"), usd90_lost=("usd90", "sum"),
                                                      usd90_passing_A1_filter=("usd90_passing_A1_filter", "sum"),
                                                      n_markets_passing_A1_filter=("usd90_passing_A1_filter", lambda x: int((x >= 100).sum()))).reset_index()
    cls["share_of_loss_usd"] = cls.usd90_lost / cls.usd90_lost.sum()
    cls["filtered_out_share"] = 1 - cls.usd90_passing_A1_filter / cls.usd90_lost
    cls.to_csv(f"{OUT}/stage2/autopsy_classes.csv", index=False, float_format="%.6g")
    bycat = u.groupby(["category", "plan_class"]).agg(n_markets=("usd90", "size"), usd90_lost=("usd90", "sum")).reset_index()
    bycat.to_csv(f"{OUT}/stage2/autopsy_by_category.csv", index=False, float_format="%.6g")
    for c in ("first90", "last90", "sched_ts", "closed_ts"):
        u[c + "_utc"] = pd.to_datetime(u[c], unit="s").dt.strftime("%Y-%m-%d %H:%M")
    u = u.sort_values("usd90", ascending=False)
    u.to_csv(f"{OUT}/stage2/autopsy_markets.csv", index=False, float_format="%.6g")
    print(pd.read_csv(f"{OUT}/stage2/autopsy_denominators.csv").round(4).to_string(index=False))
    print(cls.round(4).to_string(index=False))
    print("total loser usd at >=90c:", round(u.usd90.sum()), "| passing A1 filter:", round(u.usd90_passing_A1_filter.sum()))
    print(u[u.usd90_passing_A1_filter >= 1000].sort_values("usd90_passing_A1_filter", ascending=False)[["category", "class_rule", "usd90", "usd90_passing_A1_filter", "question"]].head(25).to_string(index=False))


if __name__ == "__main__":
    main()
