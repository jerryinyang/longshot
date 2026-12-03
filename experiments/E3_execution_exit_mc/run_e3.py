"""E3 — shared-core robustness sweeps + correlated-cluster Monte Carlo survival (blueprint §2 E3, §4).

Run on research-server after E1/E2 have built their candidate caches:
  .venv/bin/python experiments/E3_execution_exit_mc/run_e3.py [shrink exec exit plateau mc] [--sleeves weather crypto]

Every sweep row is a full hygiene row (stats.summarize: two-way cluster bootstrap >= 2,000 draws by event AND
time cluster, ex-top-3-events, ex-top-3-weeks, dollar- and equal-weighted ROI). The sweeps look for broad
plateaus; the Phase-4 defaults are the pre-declared reference point and nothing is re-tuned from these tables.

NOTE on scope: these sweeps replay the HISTORICAL tape (fill-through proxy for passive fills). The queue-aware
versions on recorded books (longshot.shadow) need weeks of recorder data and are run by the prospective
shadow scripts, not here.
"""
import argparse
import os
import time

import numpy as np
import pandas as pd

from longshot import mc, stats

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(RES, exist_ok=True)
N_DRAWS = 2000
W_GRID = [0.15, 0.20, 0.25, 0.30, 0.35, 0.50]
TAU_GRID = [0.10, 0.15, 0.20, 0.30]
LAM_GRID = [0.10, 0.15, 0.20, 0.25, 0.33]
DTAKE_GRID = [0.03, 0.04, 0.06]
EPS_GRID = [0.02, 0.03, 0.05]


def _sim(sleeve):
    if sleeve == "weather":
        from longshot.weather.sim import DEFAULTS, simulate
    else:
        from longshot.crypto.sim import DEFAULTS, simulate
    return simulate, dict(DEFAULTS)


def run(sleeve: str, **over) -> pd.DataFrame:
    simulate, _ = _sim(sleeve)
    b = simulate(over)
    if len(b) == 0:
        return b
    if "filled" in b.columns:            # weather simulate() returns intended positions incl. unfilled bids
        b = b[b["filled"].astype(bool)]
        if len(b) == 0:
            return b
    b = b.copy()
    b["week"] = pd.to_datetime(b["end_ts"], unit="s", utc=True).dt.strftime("%G-W%V")
    b["won"] = b["won"].astype(float)
    return b


def hyg(b: pd.DataFrame) -> dict:
    if len(b) == 0:
        return dict(n=0)
    d = stats.summarize(b, n_draws=N_DRAWS)
    if "exit_mode" in b:
        g = b.groupby("exit_mode").agg(n=("pnl", "size"), pnl=("pnl", "sum"), cost=("cost", "sum"))
        for k, r in g.iterrows():
            d[f"n_{k}"], d[f"pnl_{k}"], d[f"roi_{k}"] = int(r.n), float(r.pnl), float(r.pnl / r.cost) if r.cost else np.nan
    if "mode" in b:
        for k, g in b.groupby("mode"):
            d[f"n_{k}"], d[f"roi_{k}"] = len(g), stats.roi(g.pnl, g.cost)
    return d


def sweep(sleeve: str, name: str, grid: list[dict]) -> pd.DataFrame:
    rows = []
    for p in grid:
        t0 = time.time()
        b = run(sleeve, **p)
        rows.append({"sleeve": sleeve, **{k: (str(v) if isinstance(v, (dict, tuple, list)) else v) for k, v in p.items()}, **hyg(b)})
        print(f"[{sleeve}:{name}] {p} n={len(b)} roi={rows[-1].get('roi', float('nan')):+.3f} "
              f"hit_edge={rows[-1].get('hit_edge', float('nan')):+.4f} p_pos={rows[-1].get('p_pos', float('nan')):.2f} ({time.time() - t0:.1f}s)", flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(RES, f"{name}_{sleeve}.csv"), index=False)
    return out


def do_shrink(sleeve):
    return sweep(sleeve, "sweep_shrink", [dict(w=w, pool=pool) for pool in ("logodds", "linear") for w in W_GRID])


def do_exec(sleeve):
    grid = [dict(exec_mode="passive")] + [dict(exec_mode="hybrid", delta_take=d) for d in DTAKE_GRID] + [dict(exec_mode="taker")]
    return sweep(sleeve, "sweep_exec", grid)


def do_exit(sleeve):
    grid = [dict(exit="hold"), dict(exit="cashout96")] + [dict(exit="fv_overshoot", eps_exit=e) for e in EPS_GRID] + [dict(exit="2x")]
    return sweep(sleeve, "sweep_exit", grid)


def do_plateau(sleeve):
    t = sweep(sleeve, "sweep_plateau", [dict(w=w, tau_maker=tau, lam=lam) for lam in (0.10, 0.20, 0.33) for tau in TAU_GRID for w in W_GRID])
    ok = t[t.n > 0]
    # plateau read (user instruction 2026-12-03: ex-top-3 is a diagnostic, not a gate): ROI and count-based hit edge
    pos = (ok.roi > 0) & (ok.hit_edge > 0)
    summ = dict(sleeve=sleeve, cells=len(ok), cells_roi_pos=int((ok.roi > 0).sum()),
                cells_hit_edge_pos=int((ok.hit_edge > 0).sum()), cells_roi_and_hit_edge_pos=int(pos.sum()),
                cells_p_pos_ge_0_8=int((ok.p_pos >= 0.8).sum()), cells_ci_lo_pos=int((ok.roi_lo > 0).sum()),
                roi_min=float(ok.roi.min()), roi_median=float(ok.roi.median()), roi_max=float(ok.roi.max()),
                hit_edge_median=float(ok.hit_edge.median()))
    pd.DataFrame([summ]).to_csv(os.path.join(RES, f"plateau_summary_{sleeve}.csv"), index=False)
    print(summ, flush=True)
    return t


def mc_frame(sleeve: str, b: pd.DataFrame) -> pd.DataFrame:
    """Attach dependence structure for the parametric engine (see longshot.mc docstring)."""
    b = b.copy()
    if sleeve == "weather":
        b["dep_group"] = b["tcluster"].astype(str)                   # calendar date | synoptic region
        b["dep_kind"] = "exclusive"                                   # bins of one city-date ladder
        b["dep_rank"] = b["bin_order"].astype(float)
        b["event"] = b["event"].astype(str)
    else:
        b["dep_group"] = b["week"]                                    # crypto = one weekly factor across assets
        b["dep_kind"] = np.where(b["direction"] == "down", "nested_down", "nested")
        b["dep_rank"] = b["strike"].astype(float)
        b["event"] = b["asset"].astype(str) + "|" + b["week"]         # comonotone strikes within asset-week
    b["sleeve"] = sleeve
    return b[["sleeve", "week", "event", "dep_group", "dep_kind", "dep_rank", "price", "fee_rate", "mode", "q_fair",
              "f", "cost", "pnl"]]


def week_range(*frames) -> list[str]:
    ws = pd.concat([f["week"] for f in frames if len(f)])
    d = pd.to_datetime(ws + "-1", format="%G-W%V-%u")
    return list(pd.date_range(d.min(), d.max(), freq="7D").strftime("%G-W%V"))


def do_mc(sleeves, n_paths=10_000):
    rows = []
    for lam in LAM_GRID:
        frames = {}
        for s in sleeves:
            b = run(s, lam=lam, exit="hold")
            if len(b):
                frames[s] = mc_frame(s, b)
        if not frames:
            continue
        books = dict(frames)
        if len(frames) > 1:
            # one ring-fenced bankroll: sleeves share it in proportion to their sizing bankrolls
            caps = {s: float(_sim(s)[1]["bankroll"]) for s in frames}
            tot = sum(caps.values())
            books["combined"] = pd.concat([f.assign(f=f.f * caps[s] / tot) for s, f in frames.items()], ignore_index=True)
        for name, b in books.items():
            weeks = week_range(b)
            base = dict(portfolio=name, lam=lam, n_bets=len(b), hist_weeks=len(weeks),
                        max_week_stake=float(b.groupby("week").f.sum().max()))
            e = mc.empirical_mc(b, n_paths=n_paths, all_weeks=weeks)
            rows.append({**base, **e, "pass": mc.passes_survival_bar(e)})
            print(f"[mc] {name} lam={lam} empirical p_dd50={e['p_dd50']:.4f} p_ruin={e['p_ruin']:.4f} "
                  f"median={e['final_median']:.3f}", flush=True)
            for kappa in (1.0, 0.5, 0.0):
                for rho in (0.0, 0.3, 0.6):
                    p = mc.parametric_mc(b, n_paths=n_paths, rho=rho, kappa=kappa, all_weeks=weeks)
                    rows.append({**base, **p, "pass": mc.passes_survival_bar(p)})
            print(f"[mc] {name} lam={lam} parametric done", flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(RES, "mc_survival.csv"), index=False)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="*", default=["shrink", "exec", "exit", "plateau", "mc"])
    ap.add_argument("--sleeves", nargs="+", default=["weather", "crypto"])
    ap.add_argument("--paths", type=int, default=10_000)
    a = ap.parse_args()
    for w in a.what:
        if w == "mc":
            do_mc(a.sleeves, a.paths)
        else:
            for s in a.sleeves:
                {"shrink": do_shrink, "exec": do_exec, "exit": do_exit, "plateau": do_plateau}[w](s)
