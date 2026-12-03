"""Phase 5 measurement hygiene (blueprint §3): two-way cluster bootstrap, ex-top-3 ROI, calibration.

Conventions for a `bets` DataFrame (one row per simulated position):
  cost   : USDC staked incl. fees          pnl : realized net PnL in USDC
  event  : canonical event id              tcluster : time/macro cluster id (week, or date|region)
ROI is always sum(pnl)/sum(cost) (dollar-weighted); `roi_eq` is the mean of per-bet pnl/cost (equal-weighted).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def roi(pnl, cost) -> float:
    c = float(np.sum(cost))
    return float(np.sum(pnl)) / c if c > 0 else float("nan")


def _codes(s: pd.Series) -> tuple[np.ndarray, int]:
    c, u = pd.factorize(s, sort=False)
    return c, len(u)


def twoway_cluster_bootstrap_roi(bets: pd.DataFrame, n_draws: int = 2000, seed: int = 7,
                                 event_col: str = "event", time_col: str = "tcluster") -> dict:
    """Pigeonhole (two-way) cluster bootstrap of dollar-weighted ROI.

    Each draw resamples event clusters AND time clusters independently with replacement; a bet's
    weight is (multiplicity of its event) x (multiplicity of its time cluster). This respects
    dependence along both dimensions (Owen 2007 pigeonhole bootstrap; conservative). Never
    resamples individual fills.
    """
    if len(bets) == 0:
        return dict(roi=np.nan, lo=np.nan, hi=np.nan, p_pos=np.nan, n=0, n_events=0, n_tclusters=0)
    rng = np.random.default_rng(seed)
    ec, ne = _codes(bets[event_col])
    tc, nt = _codes(bets[time_col])
    pnl = bets["pnl"].to_numpy(float)
    cost = bets["cost"].to_numpy(float)
    out = np.empty(n_draws)
    for b in range(n_draws):
        we = np.bincount(rng.integers(0, ne, ne), minlength=ne)
        wt = np.bincount(rng.integers(0, nt, nt), minlength=nt)
        w = we[ec] * wt[tc]
        c = (w * cost).sum()
        out[b] = (w * pnl).sum() / c if c > 0 else np.nan
    out = out[~np.isnan(out)]
    return dict(roi=roi(pnl, cost), lo=float(np.percentile(out, 2.5)), hi=float(np.percentile(out, 97.5)),
                p_pos=float((out > 0).mean()), n=len(bets), n_events=ne, n_tclusters=nt)


def ex_top_k_roi(bets: pd.DataFrame, col: str, k: int = 3) -> float:
    """ROI after removing the k clusters (events or weeks) with the highest PnL."""
    g = bets.groupby(col)["pnl"].sum().sort_values(ascending=False)
    drop = set(g.index[:k])
    r = bets[~bets[col].isin(drop)]
    return roi(r["pnl"], r["cost"])


def hit_edge(bets: pd.DataFrame, n_draws: int = 2000, seed: int = 7, event_col: str = "event",
             time_col: str = "tcluster") -> dict:
    """Count-based edge, insensitive to payoff outliers: mean(won - breakeven) per bet, where breakeven is the
    effective entry price incl. fees (`be` column if present, else `price`). Two-way cluster bootstrap CI.

    This is the primary robustness read for long-shot sleeves: PnL is concentrated in a few winners BY DESIGN,
    so "remove the best winners" metrics are mechanically negative; the question that matters is whether bets
    win more often than their price implies, and how many independent winners back that up.
    """
    if len(bets) == 0 or "won" not in bets:
        return {}
    be = (bets["be"] if "be" in bets else bets["price"]).to_numpy(float)
    won = bets["won"].to_numpy(float)
    d = won - be
    rng = np.random.default_rng(seed)
    ec, ne = _codes(bets[event_col])
    tc, nt = _codes(bets[time_col])
    out = np.empty(n_draws)
    for b in range(n_draws):
        w = np.bincount(rng.integers(0, ne, ne), minlength=ne)[ec] * np.bincount(rng.integers(0, nt, nt), minlength=nt)[tc]
        sw = w.sum()
        out[b] = (w * d).sum() / sw if sw > 0 else np.nan
    win = bets[won > 0]
    wp = win.groupby(event_col)["pnl"].sum()
    wp = wp[wp > 0]
    eff = float(wp.sum() ** 2 / (wp ** 2).sum()) if len(wp) else 0.0
    return dict(hit=float(won.mean()), breakeven=float(be.mean()), hit_edge=float(d.mean()),
                hit_edge_lo=float(np.nanpercentile(out, 2.5)), hit_edge_hi=float(np.nanpercentile(out, 97.5)),
                p_hit_edge_pos=float(np.nanmean(out > 0)), n_win_events=int(len(wp)), eff_win_events=eff,
                top3_win_share=float(wp.nlargest(3).sum() / wp.sum()) if len(wp) else np.nan)


def summarize(bets: pd.DataFrame, n_draws: int = 2000, seed: int = 7, week_col: str = "week") -> dict:
    """One hygiene-complete summary row: full ROI (dollar + equal weighted), two-way cluster CI,
    ex-top-3-events, ex-top-3-weeks, hit rate."""
    if len(bets) == 0:
        return dict(n=0)
    bs = twoway_cluster_bootstrap_roi(bets, n_draws=n_draws, seed=seed)
    d = dict(
        n=len(bets), n_events=bs["n_events"], n_tclusters=bs["n_tclusters"],
        cost=float(bets["cost"].sum()), pnl=float(bets["pnl"].sum()),
        roi=bs["roi"], roi_lo=bs["lo"], roi_hi=bs["hi"], p_pos=bs["p_pos"],
        roi_eq=float((bets["pnl"] / bets["cost"]).mean()),
        roi_ex_top3_events=ex_top_k_roi(bets, "event", 3),
        roi_ex_top3_weeks=ex_top_k_roi(bets, week_col, 3) if week_col in bets else np.nan,
    )
    # roi_ex_top3_* are kept as secondary diagnostics only (blueprint column); they are NOT a gate for long-shot
    # sleeves — see hit_edge(). Primary robustness reads: hit_edge CI, p_pos, n_win_events / eff_win_events.
    if "won" in bets:
        d.update(hit_edge(bets, n_draws=n_draws, seed=seed))
    if "price" in bets:
        d["avg_price"] = float(bets["price"].mean())
    return d


def summarize_by(bets: pd.DataFrame, by: list[str], **kw) -> pd.DataFrame:
    rows = []
    for key, g in bets.groupby(by, observed=True, dropna=False):
        key = key if isinstance(key, tuple) else (key,)
        rows.append({**dict(zip(by, key)), **summarize(g, **kw)})
    return pd.DataFrame(rows)


# ---------- calibration ----------

def brier(p, y) -> float:
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def logloss(p, y) -> float:
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    y = np.asarray(y, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def skill_vs_market(df: pd.DataFrame, p_col: str, mkt_col: str = "p_mkt", y_col: str = "y",
                    cluster_col: str = "event", time_col: str | None = "tcluster",
                    n_draws: int = 2000, seed: int = 7) -> dict:
    """Brier skill score and log-loss improvement of `p_col` over the Polymarket mid, with a
    (two-way when time_col given) cluster bootstrap CI on the differences. Positive = model better."""
    p, m, y = (df[c].to_numpy(float) for c in (p_col, mkt_col, y_col))
    db = (m - y) ** 2 - (p - y) ** 2  # per-row Brier improvement
    pc, mc = np.clip(p, 1e-4, 1 - 1e-4), np.clip(m, 1e-4, 1 - 1e-4)
    dl = (y * np.log(pc) + (1 - y) * np.log(1 - pc)) - (y * np.log(mc) + (1 - y) * np.log(1 - mc))
    rng = np.random.default_rng(seed)
    ec, ne = _codes(df[cluster_col])
    if time_col:
        tc, nt = _codes(df[time_col])
    bb, bl = np.empty(n_draws), np.empty(n_draws)
    for b in range(n_draws):
        w = np.bincount(rng.integers(0, ne, ne), minlength=ne)[ec].astype(float)
        if time_col:
            w = w * np.bincount(rng.integers(0, nt, nt), minlength=nt)[tc]
        s = w.sum()
        bb[b] = (w * db).sum() / s if s > 0 else np.nan
        bl[b] = (w * dl).sum() / s if s > 0 else np.nan
    bm = brier(m, y)
    return dict(n=len(df), n_events=ne, brier_model=brier(p, y), brier_mkt=bm,
                bss=float(db.mean() / bm) if bm > 0 else np.nan,
                d_brier=float(db.mean()), d_brier_lo=float(np.nanpercentile(bb, 2.5)),
                d_brier_hi=float(np.nanpercentile(bb, 97.5)), p_brier_better=float(np.nanmean(bb > 0)),
                logloss_model=logloss(p, y), logloss_mkt=logloss(m, y),
                d_logscore=float(dl.mean()), d_logscore_lo=float(np.nanpercentile(bl, 2.5)),
                d_logscore_hi=float(np.nanpercentile(bl, 97.5)), p_log_better=float(np.nanmean(bl > 0)))


def reliability(p, y, edges=(0, .02, .05, .10, .15, .25, .40, .60, .80, 1.0)) -> pd.DataFrame:
    df = pd.DataFrame({"p": np.asarray(p, float), "y": np.asarray(y, float)})
    df["bin"] = pd.cut(df.p, list(edges), include_lowest=True)
    return df.groupby("bin", observed=True).agg(n=("y", "size"), p_mean=("p", "mean"), y_rate=("y", "mean")).reset_index()
