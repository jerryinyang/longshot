"""Stage 2 / step 7: population-level long-shot economics from sampled trades.

For BUY fills, by price band x {maker,taker} x category x time-to-decision:
  hit rate (share-weighted), mean price, hold-to-resolution ROI gross and net of estimated
  taker fees, with event-cluster bootstrap CIs (siblings inside one NegRisk event share
  correlated outcomes, so events, not individual markets or fills, are the resampling unit).
Reports both unweighted (equal-quota stratified sample) and stratum-weighted (using market
sampling weights from step 4) pooled calibration metrics.
Also computes forward mark-to-market drift and pre-decision non-dust maximum favourable
excursion (all-side and SELL-side).
Output: stage2_polymarket/tables/*.csv
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, PROC

TAB = os.path.join(ROOT, "stage2_polymarket", "tables"); os.makedirs(TAB, exist_ok=True)
t = pd.read_parquet(os.path.join(PROC, "trades.parquet"))
ev_raw = t.event_id.astype(str)
t["ev"] = np.where(t.event_id.notna() & (ev_raw != "") & (ev_raw != "0") & (ev_raw != "None"), ev_raw, t.condition_id)
t["w_usd"] = t.usd * t.weight
t["w_sz"] = t["size"] * t.weight
t["w_fee"] = t.fee_est * t.weight

b = t[(t.side == "BUY") & (t.price > 0) & (t.price < 1)].copy()
# Sample markets were admitted on LIFETIME share/pair volume >= 10,000. A surprise creates volume,
# so small markets are enriched for long-shot wins. Keep only fills made after the market had
# already traded >= 10,000 shares (matching Gamma's volume unit): at that moment its eligibility
# was known, which removes the selection effect without silently dropping low-price markets.
n0, m0 = len(b), b.condition_id.nunique()
b = b[b.cumvol_before >= 10000].copy()
print(f"ex-ante share-volume filter (>=10k shares) keeps {len(b)/n0:.1%} of BUY fills ({b.condition_id.nunique()}/{m0} markets, {b.ev.nunique()} events)")
b["tts"] = pd.cut(b.tts_h, [-1e9, 0, 6, 24, 168, 720, 1e9], labels=["after sched. end", "<6h", "6-24h", "1-7d", "7-30d", ">30d"]).astype(str)
b["role"] = np.where(b.is_taker, "taker", "maker")
b["pay"] = b["size"] * b.won
b["w_pay"] = b.pay * b.weight
b["ttd"] = pd.cut(b.ttd_h, [-1e9, 0, 1, 6, 24, 168, 720, 1e9], labels=["post-decision", "<1h", "1-6h", "6-24h", "1-7d", "7-30d", ">30d"]).astype(str)
rng = np.random.default_rng(7)
ORDER = ["<0.5c", "0.5-2c", "2-5c", "5-10c", "10-15c", "15-25c", "25-50c", "50-75c", "75-90c", "90c+"]


def roi_table(df, by, nboot=500):
    """Aggregate unweighted and stratum-weighted ROI with an event-cluster bootstrap."""
    rows = []
    for key, g in df.groupby(by, observed=True):
        per = g.groupby("ev").agg(
            usd=("usd", "sum"), pay=("pay", "sum"), fee=("fee_est", "sum"), sz=("size", "sum"),
            w_usd=("w_usd", "sum"), w_pay=("w_pay", "sum"), w_fee=("w_fee", "sum"), w_sz=("w_sz", "sum"),
            mkts=("condition_id", "nunique"),
        )
        ne = len(per)
        nm = int(per.mkts.sum())
        usd, pay, fee, sz = per.usd.values, per.pay.values, per.fee.values, per.sz.values
        w_usd, w_pay, w_fee, w_sz = per.w_usd.values, per.w_pay.values, per.w_fee.values, per.w_sz.values
        roi = pay.sum() / usd.sum() - 1
        net = pay.sum() / (usd.sum() + fee.sum()) - 1
        roi_w = w_pay.sum() / w_usd.sum() - 1
        net_w = w_pay.sum() / (w_usd.sum() + w_fee.sum()) - 1
        if ne >= 5:
            idx = rng.integers(0, ne, (nboot, ne))
            bs = pay[idx].sum(1) / usd[idx].sum(1) - 1
            lo, hi = np.percentile(bs, [5, 95])
            bs_w = w_pay[idx].sum(1) / w_usd[idx].sum(1) - 1
            lo_w, hi_w = np.percentile(bs_w, [5, 95])
        else:
            lo = hi = lo_w = hi_w = np.nan
        mkt_win = (g.groupby("condition_id").pay.sum() > 0).mean()
        key = key if isinstance(key, tuple) else (key,)
        rows.append(dict(
            zip(by, key),
            markets=nm, events=ne, fills=len(g), usd=usd.sum(),
            mean_price=usd.sum() / sz.sum(), hit=pay.sum() / sz.sum(),
            roi=roi, roi_net_fee=net, ci5=lo, ci95=hi,
            mean_price_w=w_usd.sum() / w_sz.sum(), hit_w=w_pay.sum() / w_sz.sum(),
            roi_w=roi_w, roi_net_fee_w=net_w, ci5_w=lo_w, ci95_w=hi_w,
            mkt_win_share=mkt_win,
        ))
    return pd.DataFrame(rows)


def save(df, name):
    df.to_csv(os.path.join(TAB, name + ".csv"), index=False)
    with pd.option_context("display.width", 260, "display.max_rows", 400, "display.float_format", "{:.3f}".format):
        print("\n==", name); print(df.to_string(index=False))


pre = b[b.ttd_h > 0]  # ex-ante fills only
x = roi_table(pre, ["band", "role"]); x["band"] = pd.Categorical(x.band, ORDER); save(x.sort_values(["band", "role"]), "calib_band_role")
ls = pre[pre.price <= 0.25]
x = roi_table(ls, ["category", "role"]); save(x.sort_values(["category", "role"]), "ls_category_role")
x = roi_table(ls, ["category", "band"]); x["band"] = pd.Categorical(x.band, ORDER); save(x.sort_values(["category", "band"]), "ls_category_band")
x = roi_table(ls, ["tts", "role"]); save(x, "ls_time_to_sched_end_role")   # ex-ante horizon (includes after sched. end)
x = roi_table(b[(b.price <= 0.25) & (b.ttd_h <= 0)], ["category", "role"]); save(x, "ls_post_decision_category")
x = roi_table(ls[ls.category == "sports"], ["sports_type", "band"]); save(x, "ls_sports_type_band")
x = roi_table(ls, ["neg_risk", "band"]); save(x, "ls_negrisk_band")
x = roi_table(ls, ["tier", "role"]); save(x, "ls_tier_role")
x = roi_table(ls, ["label", "role"]); save(x, "ls_label_role")
x = roi_table(ls, ["category", "label"]); save(x, "ls_category_label")
ls2 = ls.assign(clip=pd.cut(ls.usd, [0, 10, 100, 1000, 1e9], labels=["<$10", "$10-100", "$100-1k", ">$1k"]).astype(str))
x = roi_table(ls2, ["clip", "role"]); save(x, "ls_clipsize_role")

# ---- forward mark-to-market drift of long-shot buys
t_sorted = t.sort_values("timestamp")
px = t_sorted[["token_id", "timestamp", "price"]].rename(columns={"price": "fwd_px", "timestamp": "fwd_ts"})
res = []
for h in (1, 6, 24, 72, 168):
    q = ls[["token_id", "timestamp", "price", "size", "usd", "w_usd", "w_sz", "weight", "won", "closed_time_ts", "condition_id", "ev", "role", "category", "band"]].copy()
    q["target"] = q.timestamp + h * 3600
    q = q.sort_values("target")
    q = pd.merge_asof(q, px.sort_values("fwd_ts"), left_on="target", right_on="fwd_ts", by="token_id", direction="backward")
    settled = q.target >= q.closed_time_ts
    q["mark"] = np.where(settled, q.won.astype(float), q.fwd_px)
    q["h"] = h
    q["pay"] = q["size"] * q.mark
    q["w_pay"] = q.pay * q.weight
    q["fee_est"] = 0.0
    q["w_fee"] = 0.0
    res.append(q)
q = pd.concat(res)
x = roi_table(q, ["h", "role"]); save(x.rename(columns={"roi": "mtm_return", "hit": "mean_mark", "roi_w": "mtm_return_w", "hit_w": "mean_mark_w"}), "ls_forward_drift_role")
x = roi_table(q[q.h.isin([24, 168])], ["h", "category", "role"]); save(x.rename(columns={"roi": "mtm_return", "hit": "mean_mark", "roi_w": "mtm_return_w", "hit_w": "mean_mark_w"}), "ls_forward_drift_category")

# ---- max favourable excursion: pre-decision (ttd_h > 0) AND non-dust (usd >= 10) future prints only
# Report both all-side future prints and SELL-side future prints (where a seller actually exited).
def build_suffix_max(df_prints):
    out = {}
    for tok, g in df_prints.sort_values("timestamp").groupby("token_id", sort=False):
        ts = g.timestamp.values
        p = g.price.values
        smax = np.maximum.accumulate(p[::-1])[::-1]
        out[tok] = (ts, smax)
    return out


def lookup_mfe(idx_map, toks, timestamps):
    res_arr = np.full(len(toks), np.nan)
    for k, (tok, ts0) in enumerate(zip(toks, timestamps)):
        pair = idx_map.get(tok)
        if pair is None:
            continue
        ts, smax = pair
        i = np.searchsorted(ts, ts0, side="right")
        if i < len(smax):
            res_arr[k] = smax[i]
    return res_arr


fut_all = t[(t.ttd_h > 0) & (t.usd >= 10) & (t.price > 0) & (t.price < 1)]
fut_sell = fut_all[fut_all.side == "SELL"]
mx_all = build_suffix_max(fut_all)
mx_sell = build_suffix_max(fut_sell)

ls_nd = ls[ls.usd >= 10]
samp = ls_nd.sample(min(len(ls_nd), 150000), random_state=1).copy()
samp["mfe_all"] = lookup_mfe(mx_all, samp.token_id.values, samp.timestamp.values)
samp["mfe_sell"] = lookup_mfe(mx_sell, samp.token_id.values, samp.timestamp.values)
samp["mult_all"] = samp.mfe_all / samp.price
samp["mult_sell"] = samp.mfe_sell / samp.price
g = samp.groupby(["band", "role"]).agg(
    n=("mult_all", "size"),
    markets=("condition_id", "nunique"),
    events=("ev", "nunique"),
    won=("won", "mean"),
    p2x_all=("mult_all", lambda s: (s >= 2).mean()),
    p3x_all=("mult_all", lambda s: (s >= 3).mean()),
    p5x_all=("mult_all", lambda s: (s >= 5).mean()),
    p2x_sell=("mult_sell", lambda s: (s >= 2).mean()),
    p3x_sell=("mult_sell", lambda s: (s >= 3).mean()),
    p5x_sell=("mult_sell", lambda s: (s >= 5).mean()),
    breakeven_2x=("price", lambda s: 0.5),
).reset_index()
g["band"] = pd.Categorical(g.band, ORDER)
save(g.sort_values(["band", "role"]), "ls_mfe_band_role")
