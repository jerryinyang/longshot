"""Stage 2 / step 11: market-snapshot calibration and probability-expansion statistics.

Uses 3-hour price paths (data/processed/price_paths.parquet) of outcome token 0; token 1 is
priced at the complement. Unit of observation = one market (not dollars), so this is the
equal-market-weight view that complements the dollar-weighted trade tables.
 A. Calibration: price of each side at fixed ex-ante horizons (before the scheduled end date, or after listing) vs realised outcome.
 B. Expansion: first time a side trades in an entry band with >= 3 days to the scheduled end, then
    (i) hold to resolution, (ii) sell everything at k x entry if the path reaches it.
    Prices are bucket observations without spread, so exits are optimistic upper bounds.
Output: stage2_polymarket/tables/path_*.csv
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, PROC

TAB = os.path.join(ROOT, "stage2_polymarket", "tables"); os.makedirs(TAB, exist_ok=True)
rng = np.random.default_rng(5)
s = pd.read_parquet(os.path.join(PROC, "sample_paths.parquet")).set_index("condition_id")
pp = pd.read_parquet(os.path.join(PROC, "price_paths.parquet"))
pp = pp[pp.resolution_seconds > 0].sort_values(["condition_id", "timestamp"])
import json
yn = s.outcomes.map(lambda x: [o.lower() for o in json.loads(x)] == ["yes", "no"])

snap, exp = [], []
for cid, d in pp.groupby("condition_id", sort=False):
    if cid not in s.index:
        continue
    r = s.loc[cid]
    ts, px = d.timestamp.values, d.price.values
    close = r.closed_time_ts
    w0 = int(r.winner_index == 0)
    # Ex-ante snapshot times only. Measuring the horizon back from the REALISED close leaks the
    # outcome ("by date X" markets close early when the event happens), so horizons are taken
    # from the scheduled end date, and the market must still be open at the snapshot.
    sched = r.end_date_ts
    marks = [("end-%dd" % hd, sched - hd * 86400) for hd in (1, 3, 7, 30)] if sched > 0 else []
    marks += [("age+%dd" % ad, ts[0] + ad * 86400) for ad in (1, 7)]
    for hd, tm in marks:
        if tm >= close or tm < ts[0]:
            continue
        i = np.searchsorted(ts, tm, side="right") - 1
        if i < 0 or ts[i] < tm - 2 * 86400:
            continue
        for side, p, won in ((0, px[i], w0), (1, 1 - px[i], 1 - w0)):
            snap.append((cid, r.category, r.event_id, r.neg_risk, hd, side, bool(yn.loc[cid]), p, won, r.volume))
    for side in (0, 1):
        q = px if side == 0 else 1 - px
        won = w0 if side == 0 else 1 - w0
        ok = (ts <= (sched if sched > 0 else close) - 3 * 86400) & (ts < close)   # ex-ante: >= 3 days to SCHEDULED end
        for lo, hi, name in ((0.02, 0.05, "2-5c"), (0.05, 0.10, "5-10c"), (0.10, 0.20, "10-20c")):
            idx = np.where(ok & (q >= lo) & (q < hi))[0]
            if len(idx) == 0:
                continue
            i = idx[0]
            e = q[i]
            fut = q[i + 1:]
            mx = fut.max() if len(fut) else e
            mn_after = fut.min() if len(fut) else e
            exp.append((cid, r.category, r.event_id, r.neg_risk, side, bool(yn.loc[cid]), name, e, won, mx, (close - ts[i]) / 86400, i == 0))
S = pd.DataFrame(snap, columns=["cid", "category", "event", "neg_risk", "h_days", "side", "yesno", "p", "won", "volume"])
E_ = pd.DataFrame(exp, columns=["cid", "category", "event", "neg_risk", "side", "yesno", "band", "entry", "won", "mx", "days_left", "at_open"])
S["label"] = np.where(S.yesno, np.where(S.side == 0, "YES", "NO"), "named")
E_["label"] = np.where(E_.yesno, np.where(E_.side == 0, "YES", "NO"), "named")
S["band"] = pd.cut(S.p, [0, .02, .05, .10, .15, .25, .5, .75, .9, 1.0001], labels=["<2c", "2-5c", "5-10c", "10-15c", "15-25c", "25-50c", "50-75c", "75-90c", "90c+"], right=False).astype(str)


def cal(d, by, n=500):
    rows = []
    for k, x in d.groupby(by):
        ev = x.groupby("event").agg(p=("p", "sum"), w=("won", "sum"))
        P, W = ev.p.values, ev.w.values
        roi = W.sum() / P.sum() - 1 if P.sum() > 0 else np.nan
        if len(ev) >= 8:
            idx = rng.integers(0, len(ev), (n, len(ev)))
            b = W[idx].sum(1) / np.maximum(P[idx].sum(1), 1e-12) - 1
            lo, hi = np.percentile(b, [5, 95])
        else:
            lo = hi = np.nan
        rows.append(dict(zip(by, k if isinstance(k, tuple) else (k,)), markets=len(x), events=len(ev), mean_p=x.p.mean(), hit=x.won.mean(), roi_unit_shares=roi, ci5=lo, ci95=hi))
    return pd.DataFrame(rows)


def show(df, name):
    df.to_csv(os.path.join(TAB, name + ".csv"), index=False)
    with pd.option_context("display.width", 240, "display.max_rows", 300, "display.float_format", "{:.3f}".format):
        print("\n==", name); print(df.to_string(index=False))


show(cal(S, ["h_days", "band"]), "path_calib_horizon_band")
L = S[(S.p >= 0.02) & (S.p < 0.25)]
show(cal(L, ["category", "h_days"]), "path_ls_category_horizon")
show(cal(L[L.h_days.isin(["end-1d", "end-7d", "age+7d"])], ["category", "label"]), "path_ls_category_label")
show(cal(L, ["label", "h_days"]), "path_ls_label_horizon")
show(cal(L, ["neg_risk", "h_days"]), "path_ls_negrisk_horizon")
# selection diagnostic: the universe requires lifetime volume >= $10k, and a surprise itself creates
# volume, so small markets are enriched for long-shot wins. The bias should fade with volume.
L = L.assign(vol_tier=pd.cut(L.volume, [0, 3e4, 1e5, 1e6, 1e13], labels=["10-30k", "30-100k", "0.1-1M", ">1M"]).astype(str))
show(cal(L[L.h_days.isin(["end-1d", "end-3d", "end-7d", "age+7d"])], ["vol_tier", "label"]), "path_ls_voltier_label")
show(cal(L[L.h_days.isin(["end-1d", "end-3d", "end-7d", "age+7d"]) & (L.volume >= 1e5)], ["category"]), "path_ls_category_vol100k")

# ---- expansion / take-profit rules
E_["p"] = E_.entry
rows = []
for k, x in E_.groupby(["band"]):
    for lab, y in [("all", x)] + [(c, x[x.category == c]) for c in sorted(x.category.unique())] + [("label=" + l, x[x.label == l]) for l in ("YES", "NO", "named")]:
        if len(y) < 30:
            continue
        o = dict(band=k[0] if isinstance(k, tuple) else k, subset=lab, n=len(y), events=y.event.nunique(), mean_entry=y.entry.mean(), win=y.won.mean(),
                 hold_roi=y.won.sum() / y.entry.sum() - 1)
        for m in (2, 3, 5):
            hit = y.mx >= m * y.entry
            tgt = np.minimum(m * y.entry, 0.99)
            pay = np.where(hit, tgt, y.won)
            o[f"p_reach_{m}x"] = hit.mean()
            o[f"tp{m}x_roi"] = pay.sum() / y.entry.sum() - 1
        rows.append(o)
show(pd.DataFrame(rows), "path_expansion_rules")
