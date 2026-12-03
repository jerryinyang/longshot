"""E3 — correlated-cluster skewed-payoff Monte Carlo bankroll survival (blueprint §2 E3, §4 last bar).

Input: a `bets` table from a sleeve `simulate()` (one row per simulated position) with at least
  week      calendar/settlement week id (the jointly-sampled time cluster)
  f         stake as a fraction of bankroll at entry
  pnl, cost realized net PnL and cost (return r = pnl/cost)
and, for the parametric re-draw mode,
  price     entry price            fee_rate  taker fee rate (0 for passive fills)   mode
  q_fair    model win probability  event     canonical event id
  dep_group id of the within-week dependence group (weather: date|region; crypto: the whole week)
  dep_kind  "exclusive" (bins of one ladder: at most one wins), "nested" / "nested_down" (up / down strikes of
            one asset-week: comonotone within a direction, opposite ends of the same uniform across directions)
  dep_rank  ordering inside the event (weather: bin order; crypto: |strike distance| rank)

Two engines, both sampling whole weeks JOINTLY across every sleeve (never i.i.d. bets):
  empirical  — stationary block bootstrap of historical weeks; each sampled week contributes its realized
               portfolio return sum_i f_i r_i. Preserves every dependence that actually occurred.
  parametric — same week sampling for the *opportunity set*, but outcomes are re-drawn from q with a
               one-factor Gaussian copula per dep_group (correlation rho), exact mutual exclusivity inside
               ladders and comonotone nesting inside strike strips, and an edge haircut kappa:
               q_true = price_eff + kappa * (q_fair - price_eff). kappa=1 trusts the model, 0 = no edge.

Drawdown brake (spec §2.4.4): while drawdown from peak >= 35%, stakes are halved.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.special import ndtr


def _week_index_paths(n_weeks_hist: int, n_paths: int, horizon: int, mean_block: float, rng) -> np.ndarray:
    """Stationary (Politis-Romano) block bootstrap indices, shape (n_paths, horizon)."""
    idx = np.empty((n_paths, horizon), dtype=np.int64)
    idx[:, 0] = rng.integers(0, n_weeks_hist, n_paths)
    if mean_block <= 1:
        idx[:, 1:] = rng.integers(0, n_weeks_hist, (n_paths, horizon - 1))
        return idx
    p_new = 1.0 / mean_block
    for t in range(1, horizon):
        new = rng.random(n_paths) < p_new
        idx[:, t] = np.where(new, rng.integers(0, n_weeks_hist, n_paths), (idx[:, t - 1] + 1) % n_weeks_hist)
    return idx


def run_paths(week_returns: np.ndarray, idx: np.ndarray, brake_dd: float = 0.35, brake_scale: float = 0.5):
    """Compound weekly portfolio returns along sampled paths with the drawdown brake.

    week_returns: either (n_weeks_hist,) realized returns, or (n_paths, horizon) pre-drawn returns.
    A weekly return is at unit stake scale; with the brake on, that week's return is multiplied by brake_scale.
    Returns dict of per-path arrays: final wealth, max drawdown, min wealth.
    """
    R = week_returns[idx] if week_returns.ndim == 1 else week_returns
    n_paths, horizon = R.shape
    w = np.ones(n_paths)
    peak = np.ones(n_paths)
    maxdd = np.zeros(n_paths)
    minw = np.ones(n_paths)
    for t in range(horizon):
        dd = 1 - w / peak
        scale = np.where(dd >= brake_dd, brake_scale, 1.0)
        w = w * np.maximum(0.0, 1.0 + scale * R[:, t])
        peak = np.maximum(peak, w)
        maxdd = np.maximum(maxdd, 1 - w / peak)
        minw = np.minimum(minw, w)
    return dict(final=w, maxdd=maxdd, minw=minw)


def survival_summary(res: dict, ruin_level: float = 0.10) -> dict:
    """Blueprint §4 bars: P(maxDD >= 50%) < 10% and ruin probability < 1%.
    Ruin is defined as bankroll falling to <= `ruin_level` of its starting value at any time."""
    f, dd, mw = res["final"], res["maxdd"], res["minw"]
    return dict(
        p_dd50=float((dd >= 0.50).mean()), p_dd35=float((dd >= 0.35).mean()), p_ruin=float((mw <= ruin_level).mean()),
        dd_median=float(np.median(dd)), dd_p95=float(np.percentile(dd, 95)),
        final_p05=float(np.percentile(f, 5)), final_median=float(np.median(f)), final_mean=float(f.mean()),
        final_p95=float(np.percentile(f, 95)), p_loss=float((f < 1).mean()),
        median_log_growth=float(np.median(np.log(np.maximum(f, 1e-12)))),
    )


def weekly_returns(bets: pd.DataFrame, all_weeks: list | None = None) -> pd.Series:
    """Realized portfolio return per week: sum_i f_i * (pnl_i / cost_i). Weeks with no bets return 0."""
    r = (bets["f"] * bets["pnl"] / bets["cost"]).groupby(bets["week"]).sum()
    if all_weeks is not None:
        r = r.reindex(all_weeks, fill_value=0.0)
    return r.sort_index()


def empirical_mc(bets: pd.DataFrame, n_paths: int = 10_000, horizon: int = 52, mean_block: float = 4.0,
                 seed: int = 11, all_weeks: list | None = None, stake_scale: float = 1.0) -> dict:
    wr = weekly_returns(bets, all_weeks).to_numpy() * stake_scale
    rng = np.random.default_rng(seed)
    idx = _week_index_paths(len(wr), n_paths, horizon, mean_block, rng)
    out = survival_summary(run_paths(wr, idx))
    out.update(engine="empirical", n_hist_weeks=len(wr), week_ret_mean=float(wr.mean()), week_ret_min=float(wr.min()),
               week_ret_std=float(wr.std()))
    return out


def _draw_week(g: pd.DataFrame, m: int, rho: float, kappa: float, rng) -> np.ndarray:
    """Draw m independent realizations of one historical week's bets -> (m,) portfolio returns."""
    n = len(g)
    f = g["f"].to_numpy(float)
    price = g["price"].to_numpy(float)
    fee = np.where(g["mode"].to_numpy() == "taker", g["fee_rate"].to_numpy(float) * price * (1 - price), 0.0)
    eff = price + fee  # break-even win probability at the effective entry cost
    q = np.clip(eff + kappa * (g["q_fair"].to_numpy(float) - eff), 1e-6, 1 - 1e-6)
    win_ret, lose_ret = (1.0 - eff) / eff, -1.0
    grp_codes, n_grp = pd.factorize(g["dep_group"])[0], g["dep_group"].nunique()
    ev_codes, n_ev = pd.factorize(g["event"])[0], g["event"].nunique()
    ev_grp = np.zeros(n_ev, dtype=np.int64)
    ev_grp[ev_codes] = grp_codes
    # one uniform per event, correlated across events of the same dep_group through a common factor
    Z = rng.standard_normal((m, n_grp))
    E = rng.standard_normal((m, n_ev))
    U = ndtr(np.sqrt(rho) * Z[:, ev_grp] + np.sqrt(1 - rho) * E)  # (m, n_ev)
    kind = g["dep_kind"].to_numpy()
    rank = g["dep_rank"].to_numpy(float)
    lo = np.zeros(n)
    hi = q.copy()
    # exclusive bins: stack intervals [cum_{k-1}, cum_k) along dep_rank inside each event so at most one wins
    df = pd.DataFrame({"ev": ev_codes, "rank": rank, "q": q, "ex": kind == "exclusive"})
    ex = df[df.ex].sort_values(["ev", "rank"])
    if len(ex):
        cum = ex.groupby("ev")["q"].cumsum()
        tot = ex.groupby("ev")["q"].transform("sum").clip(lower=1.0)  # renormalise if selected bins exceed 1
        hi[ex.index] = (cum / tot).to_numpy()
        lo[ex.index] = ((cum - ex["q"]) / tot).to_numpy()
    dn = kind == "nested_down"  # down-strikes of the same asset-week sit at the opposite end of the same uniform
    lo[dn], hi[dn] = 1.0 - q[dn], 1.0
    u = U[:, ev_codes]  # (m, n)
    win = (u >= lo) & (u < hi)  # nested bets share u: the larger-q (nearer) strike wins whenever the farther does
    ret = np.where(win, win_ret, lose_ret)
    return ret @ f


def parametric_mc(bets: pd.DataFrame, n_paths: int = 10_000, horizon: int = 52, mean_block: float = 4.0,
                  rho: float = 0.3, kappa: float = 1.0, seed: int = 11, all_weeks: list | None = None,
                  stake_scale: float = 1.0) -> dict:
    """Re-draw outcomes for the historical weekly opportunity sets under copula correlation + edge haircut."""
    rng = np.random.default_rng(seed)
    weeks = sorted(all_weeks) if all_weeks is not None else sorted(bets["week"].unique())
    pos = {w: i for i, w in enumerate(weeks)}
    idx = _week_index_paths(len(weeks), n_paths, horizon, mean_block, rng)
    R = np.zeros((n_paths, horizon))
    for w, g in bets.groupby("week"):
        i = pos[w]
        mask = idx == i
        m = int(mask.sum())
        if m:
            R[mask] = _draw_week(g.reset_index(drop=True), m, rho, kappa, rng) * stake_scale
    out = survival_summary(run_paths(R, idx))
    out.update(engine="parametric", rho=rho, kappa=kappa, n_hist_weeks=len(weeks), week_ret_mean=float(R.mean()),
               week_ret_min=float(R.min()), week_ret_std=float(R.std()))
    return out


def passes_survival_bar(s: dict) -> bool:
    """Blueprint §4: P(>=50% drawdown) < 10% and ruin probability < 1% over 12 months."""
    return s["p_dd50"] < 0.10 and s["p_ruin"] < 0.01
