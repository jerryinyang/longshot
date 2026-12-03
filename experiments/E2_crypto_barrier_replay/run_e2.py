"""E2 analysis: produces every table in results/ from the cached panel. SIMULATION ONLY.

/srv/longshot/.venv/bin/python experiments/E2_crypto_barrier_replay/run_e2.py [--draws 2000] [--only sec1,sec2]
"""
from __future__ import annotations

import argparse
import os
import sys
import time

import numpy as np
import pandas as pd

from longshot import core, shadow, stats
from longshot.crypto import sim

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
os.makedirs(RES, exist_ok=True)
ap = argparse.ArgumentParser()
ap.add_argument("--draws", type=int, default=2000)
ap.add_argument("--only", default="")
ARGS = ap.parse_args()
ND = ARGS.draws
ONLY = set(filter(None, ARGS.only.split(",")))
MODELS = ["B1", "B2", "B3"]
BANDS = [0.02, 0.05, 0.10, 0.15, 0.25]
BL = ["2-5c", "5-10c", "10-15c", "15-25c"]
T0 = time.time()


def want(name):
    return not ONLY or name in ONLY


def save(df, name):
    df.to_csv(os.path.join(RES, name + ".csv"), index=False, float_format="%.5g")
    print(f"\n=== {name} ({time.time()-T0:.0f}s) rows={len(df)}", flush=True)
    if os.environ.get("E2_VERBOSE"):
        print(df.to_string(max_rows=80, max_colwidth=28), flush=True)


def regime(q):
    return np.where(q == "2026Q1", "quiet_2026Q1", np.where(q == "2026Q3", "volatile_2026Q3", "other"))


def hyg(b, by, **kw):
    """Hygiene-complete table: n, n_events, n_weeks, ROI (dollar + equal weighted), two-way cluster CI,
    ex-top-3-events, ex-top-3-weeks."""
    if len(b) == 0:
        return pd.DataFrame()
    t = stats.summarize_by(b, by, n_draws=ND, **kw) if by else pd.DataFrame([stats.summarize(b, n_draws=ND, **kw)])
    return t.rename(columns={"n_tclusters": "n_weeks"})


def views(b):
    """Standard cuts of a bet table."""
    b = b.copy()
    b["regime"] = regime(b.quarter.to_numpy())
    b["band2"] = np.where(b.price >= 0.10, "10-25c", b.band)
    out = [hyg(b, []).assign(cut="ALL")]
    for by in (["payoff"], ["regime"], ["quarter"], ["band"], ["band2"], ["mode"], ["payoff", "regime"], ["payoff", "band"],
               ["regime", "band"], ["regime", "band2"], ["asset"], ["direction"]):
        t = hyg(b, by)
        if len(t):
            t["cut"] = "x".join(by)
            out.append(t)
    return pd.concat(out, ignore_index=True)


P0 = dict(sim.DEFAULTS, sizing="flat", flat_usd=100.0)
panel = sim.load_panel()
print("panel", panel.shape, "markets", panel.market_id.nunique(), flush=True)

# ---------------------------------------------------------------- coverage
if want("coverage"):
    u = pd.read_parquet(os.path.join(sim.DATA, "universe.parquet"))
    u["quarter"] = pd.to_datetime(u.end_ts, unit="s").dt.to_period("Q").astype(str)
    inp = set(panel.market_id.unique())
    u["in_panel"] = u.market_id.isin(inp)
    save(u.groupby(["payoff", "quarter"]).agg(markets=("market_id", "size"), vol_ge_10k=("volume", lambda x: int((x >= 1e4).sum())),
                                              in_panel=("in_panel", "sum"), volume_shares=("volume", "sum"),
                                              fee_markets=("fees_enabled", "sum")).reset_index(), "coverage_by_quarter")
    save(u.groupby(["payoff", "asset"]).agg(markets=("market_id", "size"), vol_ge_10k=("volume", lambda x: int((x >= 1e4).sum())),
                                            in_panel=("in_panel", "sum")).reset_index(), "coverage_by_asset")
    v = pd.read_parquet(os.path.join(sim.DATA, "validation.parquet"))
    ok = v[v.status == "ok"].assign(agree=lambda d: d.y_ref == d.y_pm)
    ok["quarter"] = pd.to_datetime(ok.end_ts, unit="s").dt.to_period("Q").astype(str)
    rows = [dict(cut="ALL", payoff="ALL", n=len(ok), agree=ok.agree.mean())]
    rows += [dict(cut="payoff", payoff=k, n=len(g), agree=g.agree.mean()) for k, g in ok.groupby("payoff")]
    rows += [dict(cut="vol>=10k", payoff=k, n=len(g), agree=g.agree.mean()) for k, g in ok[ok.volume >= 1e4].groupby("payoff")]
    rows += [dict(cut="status", payoff=k, n=n, agree=np.nan) for k, n in v.status.value_counts().items()]
    save(pd.DataFrame(rows), "parser_validation")
    tr = panel.groupby("market_id").truncated.first()
    print("truncated tapes:", int(tr.sum()), "of", len(tr))

# ---------------------------------------------------------------- calibration
if want("calibration"):
    P, d, A = sim.prepare(P0)
    c = d[A["elig"]].copy()
    c["regime"] = regime(c.quarter.to_numpy())
    c["band"] = pd.cut(c.p_mkt, BANDS, labels=BL, include_lowest=True).astype(str)
    c["band2"] = np.where(c.p_mkt >= 0.10, "10-25c", c.band)
    rows = []
    for mdl in MODELS:
        c[f"s_{mdl}"] = core.shrink(c[f"p_{mdl}"].clip(1e-4, 1 - 1e-4), c.p_mkt, 0.25)
    cuts = [("ALL", c)] + [(f"payoff={k}", g) for k, g in c.groupby("payoff")] + \
           [(f"regime={k}", g) for k, g in c.groupby("regime")] + [(f"band={k}", g) for k, g in c.groupby("band")] + \
           [(f"{k[0]}|{k[1]}", g) for k, g in c.groupby(["payoff", "regime"])] + \
           [("native_dvol_only(BTC,ETH)", c[~c.b1_proxy])] + [("two_sided_quote_only", c[c.two_sided])]
    for name, g in cuts:
        for mdl in MODELS:
            for kind, col in (("raw", f"p_{mdl}"), ("shrunk_w0.25", f"s_{mdl}")):
                gg = g.assign(_p=g[col].clip(1e-4, 1 - 1e-4))
                s = stats.skill_vs_market(gg, "_p", "p_mkt", "y", "event", "week", n_draws=ND)
                rows.append(dict(cut=name, model=mdl, prob=kind, n_weeks=g.week.nunique(), n_markets=g.market_id.nunique(), **s))
    save(pd.DataFrame(rows), "calibration_vs_mid")
    rel = []
    for col in ["p_mkt"] + [f"p_{m}" for m in MODELS]:
        r = stats.reliability(c[col].clip(0, 1), c.y)
        r["prob"] = col
        rel.append(r)
    save(pd.concat(rel), "reliability")

# ---------------------------------------------------------------- baseline (no model) + deciles
if want("baseline"):
    P, d, A = sim.prepare(P0)
    c = d[A["elig"]].copy()
    c["regime"] = regime(c.quarter.to_numpy())
    c["_fee"] = sim.fee_per_share(c.next_buy_px.fillna(0.5).to_numpy(), c.fee_rate.to_numpy(), c.fee_exp.to_numpy())
    tk = c[np.isfinite(c.next_buy_px) & (c.next_buy_px >= 0.02) & (c.next_buy_px <= 0.25)].copy()
    tk["price"] = tk.next_buy_px
    tk["cost"] = 100.0
    tk["pnl"] = 100.0 * (tk.y - tk.price - tk._fee) / (tk.price + tk._fee)
    tk["won"] = tk.y
    tk["be"] = tk.price + tk._fee
    tk["tcluster"] = tk.week
    pv = c[np.isfinite(c.bid_est) & (c.bid_est >= 0.02) & (c.min_sell_px < c.bid_est - 1e-9)].copy()
    pv["price"] = pv.bid_est
    pv["cost"] = 100.0
    pv["pnl"] = 100.0 * (pv.y - pv.price) / pv.price
    pv["won"] = pv.y
    pv["tcluster"] = pv.week
    out = []
    for nm, b in (("taker_next_ask_print", tk), ("passive_join_bid_through_fill", pv)):
        b["band"] = pd.cut(b.price, BANDS, labels=BL, include_lowest=True).astype(str)
        b["band2"] = np.where(b.price >= 0.10, "10-25c", b.band)
        for by in ([], ["payoff"], ["regime"], ["band"], ["band2"], ["payoff", "band"], ["regime", "band"], ["payoff", "regime"], ["quarter"]):
            t = hyg(b, by)
            t["cut"] = "x".join(by) or "ALL"
            t["exec"] = nm
            out.append(t)
    save(pd.concat(out, ignore_index=True), "baseline_all_candidates")
    dec = []
    for mdl in MODELS:
        for pay in ("TOUCH", "TERMINAL"):
            for reg in ("ALL", "quiet_2026Q1", "volatile_2026Q3"):
                b = tk[(tk.payoff == pay) & ((reg == "ALL") | (tk.regime == reg))].copy()
                if len(b) < 200:
                    continue
                b["ratio"] = b[f"p_{mdl}"] / b.p_mkt
                b["decile"] = pd.qcut(b.ratio, 10, labels=False, duplicates="drop")
                t = hyg(b, ["decile"])
                t["ratio_med"] = b.groupby("decile").ratio.median().to_numpy()
                t["model"], t["payoff"], t["regime"] = mdl, pay, reg
                dec.append(t)
    save(pd.concat(dec, ignore_index=True), "deciles_model_over_market_taker")

# ---------------------------------------------------------------- FV-PTB at pre-declared Phase-4 defaults
if want("strategy"):
    out = []
    for mdl in MODELS:
        for ex in ("passive", "hybrid", "taker"):
            b = sim.simulate({**P0, "model": mdl, "exec_mode": ex})
            if len(b) == 0:
                continue
            t = views(b)
            t.insert(0, "model", mdl)
            t.insert(1, "exec_mode", ex)
            out.append(t)
    save(pd.concat(out, ignore_index=True), "strategy_defaults")

# ---------------------------------------------------------------- adverse selection on passive bids
if want("adverse"):
    out = []
    for mdl in MODELS:
        P, d, A = sim.prepare({**P0, "model": mdl, "exec_mode": "passive"})
        c = d[A["post"]].copy()
        c["price"] = A["bid"][A["post"]]
        c["filled"] = A["pas_fill"][A["post"]]
        c["p_sh"] = A["p_sh"][A["post"]]
        c["cost"] = 100.0
        c["pnl"] = 100.0 * (c.y - c.price) / c.price
        c["won"] = c.y
        c["tcluster"] = c.week
        t = hyg(c, ["filled"])
        t["mean_p_shrunk"] = c.groupby("filled").p_sh.mean().to_numpy()
        t["cut"] = "ALL"
        t2 = hyg(c, ["payoff", "filled"])
        t2["cut"] = "payoff"
        t = pd.concat([t, t2])
        t.insert(0, "model", mdl)
        t["fill_rate"] = float(c.filled.mean())
        out.append(t)
    save(pd.concat(out, ignore_index=True), "adverse_selection_passive")

# ---------------------------------------------------------------- plateau (compact; E3 runs the big sweep)
if want("plateau"):
    rows = []
    for mdl in MODELS:
        for w in (0.15, 0.25, 0.35, 0.50):
            for tau in (0.10, 0.20, 0.30):
                b = sim.simulate({**P0, "model": mdl, "w": w, "tau_maker": tau, "exec_mode": "hybrid"})
                if len(b):
                    rows.append(dict(model=mdl, w=w, tau_maker=tau, **stats.summarize(b, n_draws=ND)))
    for pool in ("linear",):
        for mdl in MODELS:
            b = sim.simulate({**P0, "model": mdl, "pool": pool})
            if len(b):
                rows.append(dict(model=mdl, w=0.25, tau_maker=0.20, pool=pool, **stats.summarize(b, n_draws=ND)))
    save(pd.DataFrame(rows).rename(columns={"n_tclusters": "n_weeks"}), "plateau_w_tau")

# ---------------------------------------------------------------- exits
if want("exits"):
    out = []
    for mdl in ("B3", "B2"):
        for ex in ("hold", "cashout96", "fv_overshoot", "2x"):
            b = sim.simulate({**P0, "model": mdl, "exit": ex})
            if len(b) == 0:
                continue
            t = pd.concat([hyg(b, []).assign(exit_mode="ALL"), hyg(b, ["exit_mode"])])
            t.insert(0, "model", mdl)
            t.insert(1, "exit_rule", ex)
            out.append(t)
    save(pd.concat(out, ignore_index=True), "exit_rules")

# ---------------------------------------------------------------- sensitivities
if want("sens"):
    rows = []
    var = {"default": {}, "fee_current_1pct_all_history": {"fee_override": (0.01, 1.0)}, "fill_rule_touch": {"fill_rule": "touch"},
           "min_shares_0": {"min_shares": 0.0}, "min_shares_50k": {"min_shares": 50000.0},
           "band_7-25c(spec primary)": {"p_lo": 0.07}, "two_sided_quotes_only": {"max_stale_two_sided": True},
           "delta_as_0.005": {"delta_as": 0.005}, "delta_as_0.02": {"delta_as": 0.02}}
    for mdl in MODELS:
        for nm, kv in var.items():
            for ex in ("passive", "hybrid"):
                b = sim.simulate({**P0, "model": mdl, "exec_mode": ex, **kv})
                if len(b):
                    rows.append(dict(model=mdl, variant=nm, exec_mode=ex, **stats.summarize(b, n_draws=ND)))
    save(pd.DataFrame(rows).rename(columns={"n_tclusters": "n_weeks"}), "sensitivity")

# ---------------------------------------------------------------- tape-based CLV PROXY (user-approved)
if want("clv"):
    from longshot.crypto.build import tape_side
    out = []
    for mdl in MODELS:
        b = sim.simulate({**P0, "model": mdl, "exec_mode": "hybrid"})
        if len(b) == 0:
            continue
        b["clv_key"] = b.market_id.astype(str) + "_" + b.side.astype(str)
        prints, fill_ts = {}, np.full(len(b), np.nan)
        for i, r in enumerate(b.itertuples()):
            tr = pd.read_parquet(os.path.join(sim.DATA, "trades", r.condition_id + ".parquet"))
            ts_, px, sz, isbuy = tape_side(tr, int(r.side))
            prints[r.clv_key] = (ts_, px)
            w = (ts_ > r.ts_entry) & (ts_ <= r.ts_entry + 12 * 3600)
            hit = w & (isbuy if r.mode == "taker" else (~isbuy & (px < r.price - 1e-9)))
            k = np.nonzero(hit)[0]
            if len(k):
                fill_ts[i] = ts_[k[0]]
        b["ts_decision"] = b.ts_entry
        b["ts_entry"] = np.where(np.isfinite(fill_ts), fill_ts, b.ts_entry)  # CLV clock starts at the fill print
        c = shadow.tape_clv(b, prints, t_col="ts_entry", end_col="end_ts")
        c["all"] = "ALL"
        c["regime"] = regime(c.quarter.to_numpy())
        for by in (["all"], ["mode"], ["mode", "payoff"], ["mode", "regime"]):
            t = shadow.tape_clv_summary(c, by, n_draws=ND)
            t.insert(0, "model", mdl)
            t["cut"] = "x".join(by)
            out.append(t)
    save(pd.concat(out, ignore_index=True), "tape_clv_proxy")

# ---------------------------------------------------------------- cluster-cap stress (Kelly, chronological)
if want("caps"):
    rows = []
    capsets = {"uncapped_event_kelly": dict(pos=None, event=None, week=None, portfolio=1.0),
               "tier1+2_only": dict(week=None), "week_3%": dict(week=0.03), "week_4% (spec)": dict(week=0.04),
               "week_6%": dict(week=0.06)}
    for mdl in MODELS:
        for lam in (0.20,):
            for nm, cp in capsets.items():
                B = 20000.0
                b = sim.simulate({**sim.DEFAULTS, "model": mdl, "lam": lam, "caps": cp, "bankroll": B})
                if len(b) == 0:
                    continue
                e = sim.equity_curve(b, B)
                e["q"] = pd.to_datetime(e.ts, unit="s").dt.to_period("Q").astype(str)

                def dd_in(q):
                    s = e[e.q == q]
                    if len(s) == 0:
                        return np.nan
                    start = e[e.ts < s.ts.min()].equity.iloc[-1] if (e.ts < s.ts.min()).any() else B
                    eq = np.concatenate([[start], s.equity.to_numpy()])
                    return float((eq / np.maximum.accumulate(eq) - 1).min())

                def ret_in(q):
                    s = b[pd.to_datetime(b.ts_exit, unit="s").dt.to_period("Q").astype(str) == q]
                    return float(s.pnl.sum() / B)
                rows.append(dict(model=mdl, lam=lam, caps=nm, n=len(b), final_equity=float(e.equity.iloc[-1]),
                                 total_return=float(e.equity.iloc[-1] / B - 1), max_dd=float(e.dd.min()),
                                 dd_2026Q1=dd_in("2026Q1"), pnl_2026Q1_pct_B=ret_in("2026Q1"), dd_2026Q3=dd_in("2026Q3"),
                                 pnl_2026Q3_pct_B=ret_in("2026Q3"), mean_f=float(b.f.mean()), max_f=float(b.f.max()),
                                 staked=float(b.cost.sum()), roi_on_staked=float(b.pnl.sum() / b.cost.sum()),
                                 worst_week_pnl_pct_B=float(b.groupby("week").pnl.sum().min() / B)))
    save(pd.DataFrame(rows), "cluster_cap_stress")
print("done", f"{time.time()-T0:.0f}s")
