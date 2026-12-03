"""E1 analysis runner -> experiments/E1_weather_replay/results/*.csv

Run (server): python -m longshot.weather.run_e1 [--draws 2000]
"""
from __future__ import annotations

import argparse
import os

import numpy as np
import pandas as pd

from .. import core, shadow, stats
from . import sim

RES = "/srv/longshot/experiments/E1_weather_replay/results"


def save(df: pd.DataFrame, name: str):
    df.to_csv(os.path.join(RES, name + ".csv"), index=False, float_format="%.5g")
    print(f"\n== {name}\n{df.round(4).to_string(index=False)}", flush=True)


def summ(df, label: dict, draws):
    f = sim.filled(df) if len(df) else df
    return {**label, **(stats.summarize(f, n_draws=draws) if len(f) else dict(n=0))}


def calibration(c: pd.DataFrame, draws: int):
    base = c[np.isfinite(c.p_mkt) & (c.p_mkt > 0) & (c.p_mkt < 1) & (c.n_train > 0) & c.truth_ok].copy()
    base["y"] = base.y.astype(float)
    base["p_shr_log"] = core.shrink(base.p_model, base.p_mkt.clip(1e-4, 1 - 1e-4), 0.325, "logodds")
    base["p_shr_lin"] = core.shrink(base.p_model, base.p_mkt, 0.325, "linear")
    rows = []
    subsets = {"all_bins": base, "band_6_24c": base[(base.p_mkt >= 0.06) & (base.p_mkt <= 0.24)],
               "band_6_24c_liquid": base[(base.p_mkt >= 0.06) & (base.p_mkt <= 0.24) & (base.vol_before >= 10000)]}
    for sname, s in subsets.items():
        for lead in ["all"] + sorted(s.lead_h.unique(), reverse=True):
            g = s if lead == "all" else s[s.lead_h == lead]
            if g.event.nunique() < 30:
                continue
            for col, mname in (("p_emos", "EMOS"), ("p_model", "EMOS+intraday"), ("p_shr_log", "shrunk_logodds_w0.325"),
                               ("p_shr_lin", "shrunk_linear_w0.325")):
                r = stats.skill_vs_market(g, col, n_draws=draws)
                rows.append(dict(subset=sname, lead_h=lead, model=mname, n=r["n"], n_events=r["n_events"],
                                 n_tclusters=g.tcluster.nunique(), brier_model=r["brier_model"], brier_mkt=r["brier_mkt"],
                                 bss=r["bss"], d_brier=r["d_brier"], d_brier_lo=r["d_brier_lo"], d_brier_hi=r["d_brier_hi"],
                                 d_logscore=r["d_logscore"], d_logscore_lo=r["d_logscore_lo"],
                                 d_logscore_hi=r["d_logscore_hi"], p_brier_better=r["p_brier_better"],
                                 p_log_better=r["p_log_better"]))
    save(pd.DataFrame(rows), "calibration_vs_mid")
    rel = []
    for col in ("p_mkt", "p_model", "p_shr_log"):
        x = stats.reliability(base[col], base.y)
        x.insert(0, "prob", col)
        rel.append(x)
    save(pd.concat(rel), "reliability")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=2000)
    a = ap.parse_args()
    D = a.draws
    os.makedirs(RES, exist_ok=True)
    d = sim.load()
    c = d["c"]
    cov = c.drop_duplicates("event").assign(month=lambda x: x.date.str[:7]).groupby("month").agg(
        events=("event", "size"), cities=("city", "nunique")).reset_index()
    save(cov, "coverage_events_with_tape")
    # representativeness of the pulled subset vs the full parsed universe (outcome-blind md5(event_id) pull order)
    ev = pd.read_parquet(os.path.join(sim.ROOT, "events.parquet"))
    ev["in_sample"] = ev.event.isin(set(c.event))
    ev["month"] = ev.date.str[:7]
    rep = []
    for by in ("fam", "region", "month", "unit"):
        g = ev.groupby(by).agg(universe=("event", "size"), sample=("in_sample", "sum"),
                               univ_ladder_vol=("ladder_volume", "sum")).reset_index().rename(columns={by: "key"})
        g["sample_ladder_vol"] = ev[ev.in_sample].groupby(by).ladder_volume.sum().reindex(g.key).to_numpy()
        g.insert(0, "dim", by)
        rep.append(g)
    rep = pd.concat(rep)
    rep["univ_share"] = rep.universe / len(ev)
    rep["sample_share"] = rep["sample"] / ev.in_sample.sum()
    rep["univ_vol_share"] = rep.univ_ladder_vol / ev.ladder_volume.sum()
    rep["sample_vol_share"] = rep.sample_ladder_vol / ev[ev.in_sample].ladder_volume.sum()
    save(rep, "sample_vs_universe")
    save(pd.DataFrame([dict(universe_events=len(ev), sample_events=int(ev.in_sample.sum()),
                            univ_median_ladder_vol=ev.ladder_volume.median(),
                            sample_median_ladder_vol=ev[ev.in_sample].ladder_volume.median(),
                            univ_mean_ladder_vol=ev.ladder_volume.mean(),
                            sample_mean_ladder_vol=ev[ev.in_sample].ladder_volume.mean())]), "sample_size")
    calibration(c, D)

    # ---------- baseline (pre-declared Phase-4 Sleeve A defaults), hold-to-resolution ----------
    base = sim.simulate({})
    f = sim.filled(base)
    f["band"] = pd.cut(f.price, [0.06, 0.10, 0.15, 0.2401], labels=["6-10c", "10-15c", "15-24c"], include_lowest=True).astype(str)
    rows = [summ(base, dict(slice="ALL hybrid"), D)]
    for by in ("mode", "lead_h", "band", "region", "fam"):
        for k, g in f.groupby(by):
            rows.append({"slice": f"{by}={k}", **stats.summarize(g, n_draws=D)})
    for em in ("passive", "taker"):
        rows.append(summ(sim.simulate(dict(exec_mode=em)), dict(slice=f"ALL exec_mode={em}"), D))
    rows.append(summ(sim.simulate(dict(truth_ok_only=False)), dict(slice="ALL hybrid, incl. unreliable station groups"), D))
    rows.append(summ(sim.simulate(dict(intraday=False)), dict(slice="ALL hybrid, EMOS without intraday truncation"), D))
    rows.append(summ(sim.simulate(dict(pool="linear")), dict(slice="ALL hybrid, linear pooling"), D))
    save(pd.DataFrame(rows), "roi_baseline")
    by_city = stats.summarize_by(f, ["city"], n_draws=500).sort_values("pnl")
    save(by_city, "roi_by_city")
    f.groupby("week").agg(n=("pnl", "size"), cost=("cost", "sum"), pnl=("pnl", "sum")).reset_index().to_csv(
        os.path.join(RES, "weekly_pnl_baseline.csv"), index=False)

    # ---------- tape-based CLV PROXY (not live mid CLV): last YES-equivalent print after the FILL time ----------
    prints = {}
    for bi in f.bin_idx.unique():
        o0, o1 = d["off"][bi], d["off"][bi + 1]
        prints[bi] = (d["ts"][o0:o1], d["px"][o0:o1])
    fc = shadow.tape_clv(f, prints, t_col="ts_fill", end_col="end_ts")
    fc["all"] = "ALL"
    clv = pd.concat([shadow.tape_clv_summary(fc, ["all"], n_draws=D).rename(columns={"all": "mode"}),
                     shadow.tape_clv_summary(fc, ["mode"], n_draws=D)])
    save(clv, "tape_clv_proxy")

    # ---------- adverse selection: passive bids filled vs unfilled ----------
    pas = sim.simulate(dict(exec_mode="passive"))
    pas["edge_per_share"] = pas.won - pas.price
    ad = pas.groupby("filled").agg(n=("won", "size"), n_events=("event", "nunique"), avg_bid=("price", "mean"),
                                   hit=("won", "mean"), p_shrunk=("p_shrunk", "mean"), p_mkt=("p_mkt", "mean"),
                                   edge_per_share=("edge_per_share", "mean")).reset_index()
    ad["roi_if_held"] = ad.edge_per_share / ad.avg_bid
    save(ad, "adverse_selection_passive")

    # ---------- layer-1 filter sensitivity ----------
    rows = []
    for mv, ml in ((0, 0), (2000, 0), (10000, 0), (10000, 5000), (25000, 5000), (10000, 20000)):
        rows.append(summ(sim.simulate(dict(min_vol=mv, min_ladder_usd=ml)), dict(min_share_vol=mv, min_ladder_usd=ml), D))
    save(pd.DataFrame(rows), "filter_sensitivity")

    # ---------- exit policy ----------
    rows, modes = [], []
    for pol in ("hold", "cashout96", "fv_overshoot", "2x"):
        s = sim.simulate(dict(exit=pol))
        rows.append(summ(s, dict(exit=pol), D))
        g = sim.filled(s)
        for m, gg in g.groupby("exit_mode"):
            modes.append(dict(exit=pol, exit_mode=m, n=len(gg), cost=gg.cost.sum(), pnl=gg.pnl.sum(),
                              roi=gg.pnl.sum() / gg.cost.sum(), avg_exit_px=gg.exit_px.mean()))
    save(pd.DataFrame(rows), "exit_policy")
    save(pd.DataFrame(modes), "exit_policy_by_mode")

    # ---------- capacity curve ----------
    rows = []
    for B in (1000, 2500, 5000, 10000, 25000):
        for em in ("hybrid", "passive"):
            s = sim.simulate(dict(bankroll=B, exec_mode=em))
            g = sim.filled(s)
            r = summ(s, dict(bankroll=B, exec_mode=em), D)
            if len(g):
                days = max(1, (pd.to_datetime(g.date).max() - pd.to_datetime(g.date).min()).days + 1)
                r.update(fill_ratio_usd=g.cost.sum() / (s.want_shares * s.price).sum(), pnl_over_bankroll=g.pnl.sum() / B,
                         avg_daily_deployed=g.cost.sum() / days, median_clip=g.cost.median(), span_days=days)
            rows.append(r)
    save(pd.DataFrame(rows), "capacity_curve")

    # ---------- small plateau preview (full sweep belongs to E3) ----------
    rows = []
    for w in (0.15, 0.25, 0.325, 0.5):
        for tm in (0.10, 0.20, 0.35):
            for lam in (0.10, 0.175, 0.25):
                s = sim.filled(sim.simulate(dict(w=w, tau_maker=tm, lam=lam)))
                rows.append(dict(w=w, tau_maker=tm, lam=lam, n=len(s), n_events=s.event.nunique() if len(s) else 0,
                                 cost=s.cost.sum() if len(s) else 0, roi=stats.roi(s.pnl, s.cost) if len(s) else np.nan,
                                 roi_ex_top3_events=stats.ex_top_k_roi(s, "event") if len(s) else np.nan,
                                 roi_ex_top3_weeks=stats.ex_top_k_roi(s, "week") if len(s) else np.nan))
    save(pd.DataFrame(rows), "plateau_preview")


if __name__ == "__main__":
    main()
