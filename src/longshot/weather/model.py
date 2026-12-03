"""E1 fair-value engine: resolution-rule truth reconstruction, point-in-time forecast features,
walk-forward station EMOS with intraday METAR conditioning, joint ladder probabilities.

All temperatures are handled in °C internally; bins are evaluated in the market's unit with the rule's
round-half-up-to-whole-degree convention (V = floor(Y_unit + 0.5)).
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd
from scipy import stats as sps

LEADS_H = [42, 30, 18, 15, 12, 9, 6]  # hours before the ex-ante local-day end (local 06:00 D-1, 18:00 D-1, 06/09/12/15/18:00 D)
OBS_LAG_S = 15 * 60                   # a METAR is assumed usable 15 min after its timestamp
FCST_LAG_H = 8                        # previous_day{k} forecast usable only if valid_time - 24k h + 8h <= t
METAR_RULE_START = "2026-10-23"       # routine-only T-group rule in force from this observation date
T_DF = 6.0
MODELS = ["gfs_seamless", "ecmwf_ifs025", "icon_seamless"]


def routine_only(icao: str, date: str) -> bool:
    """True where the qualifying set is routine METARs only and the archive tags them reliably (US stations)."""
    return date >= METAR_RULE_START and icao.startswith("K")


def c_to_unit(x, unit):
    return x * 9.0 / 5.0 + 32.0 if unit == "F" else x


def unit_to_c(x, unit):
    return (x - 32.0) * 5.0 / 9.0 if unit == "F" else x


def round_half_up(x):
    return np.floor(np.asarray(x, dtype=float) + 0.5)


class StationData:
    """Hourly forecasts (previous_day1..3 per model) and METAR series for one station, as numpy arrays."""

    def __init__(self, root: str, icao: str):
        f = pd.read_parquet(os.path.join(root, "forecast", icao + ".parquet")).sort_values("valid")
        self.h0 = int(f.valid.iloc[0].timestamp())
        self.nh = len(f)
        self.F = {k: np.stack([f[f"{m}_d{k}"].to_numpy("float64") for m in MODELS]) for k in (1, 2, 3)}
        o = pd.read_parquet(os.path.join(root, "metar", icao + ".parquet")).sort_values("valid")
        best = o.t10.where(o.t10.notna(), o.tb)
        best = best.where((best > -70) & (best < 60))     # drop physically impossible decodes
        o = o[best.notna()]
        best = best[best.notna()]
        self.ot = ((o.valid - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy("int64")
        self.ob = best.to_numpy("float64")          # best temp: T-group tenths else body whole °C
        self.obody = o.tb.to_numpy("float64")
        self.routine = (o.rtype == "METAR").to_numpy()

    def obs_max(self, t0: int, t1: int, routine_only: bool, body_only: bool = False) -> float:
        """Max temp of reports with t0 <= ts < t1 (°C); nan if none."""
        i, j = np.searchsorted(self.ot, t0, "left"), np.searchsorted(self.ot, t1, "left")
        if j <= i:
            return np.nan
        v = (self.obody if body_only else self.ob)[i:j]
        if routine_only:
            v = v[self.routine[i:j]]
        v = v[~np.isnan(v)]
        return float(v.max()) if len(v) else np.nan

    def n_obs(self, t0: int, t1: int) -> int:
        return int(np.searchsorted(self.ot, t1, "left") - np.searchsorted(self.ot, t0, "left"))

    def last_obs(self, t: int, back_s: int = 3 * 3600):
        j = np.searchsorted(self.ot, t, "right") - 1
        if j < 0 or self.ot[j] < t - back_s:
            return np.nan, -1
        return float(self.ob[j]), int(self.ot[j])

    def fcst_rem_max(self, t: int, t_from: int, t_to: int) -> float:
        """Mean over models of the max forecast over valid hours in [t_from, t_to), each hour taken from the
        freshest previous_day{k} run that was issued AND published before t (k >= ceil((v - t + lag)/24h))."""
        i0 = max(0, int(np.ceil((t_from - self.h0) / 3600)))
        i1 = min(self.nh, int(np.ceil((t_to - self.h0) / 3600)))
        if i1 <= i0:
            return np.nan
        idx = np.arange(i0, i1)
        v = self.h0 + idx * 3600
        k = np.clip(np.ceil((v - t + FCST_LAG_H * 3600) / 86400.0), 1, None).astype(int)
        if (k > 3).any():
            idx, k = idx[k <= 3], k[k <= 3]
            if not len(idx):
                return np.nan
        vals = np.full((len(MODELS), len(idx)), np.nan)
        for kk in (1, 2, 3):
            m = k == kk
            if m.any():
                vals[:, m] = self.F[kk][:, idx[m]]
        ok = np.isfinite(vals).any(axis=1)
        if not ok.any():
            return np.nan
        return float(np.nanmean(np.nanmax(vals[ok], axis=1)))

    def fcst_at(self, t: int) -> float:
        i = int((t - self.h0) // 3600)
        if i < 0 or i >= self.nh:
            return np.nan
        with np.errstate(all="ignore"):
            x = self.F[1][:, i]
            return float(np.nanmean(x)) if np.isfinite(x).any() else np.nan


def features(sd: StationData, day_start: int, day_end: int, lead_h: int, routine_only: bool) -> dict:
    """Point-in-time features at t = day_end - lead_h for one station-day, plus training targets."""
    t = day_end - lead_h * 3600
    t_obs = t - OBS_LAG_S
    run_from = max(t_obs, day_start)
    m_run = sd.obs_max(day_start, t_obs, routine_only) if t_obs > day_start else np.nan
    f_rem = sd.fcst_rem_max(t, max(t, day_start), day_end)
    ob, ots = sd.last_obs(t_obs)
    fc_now = sd.fcst_at(ots) if ots > 0 else np.nan
    delta = ob - fc_now if (np.isfinite(ob) and np.isfinite(fc_now)) else 0.0
    return dict(t=t, m_run=m_run, f_rem=f_rem, delta=delta,
                y_fut=sd.obs_max(run_from, day_end, routine_only),      # target (future part of the day)
                y_day=sd.obs_max(day_start, day_end, routine_only))


def walk_forward_fit(tr: pd.DataFrame, min_train: int = 60, refit_days: int = 7, gap_days: int = 3,
                     max_train: int = 365, sd_days: int = 90) -> pd.DataFrame:
    """Expanding-window EMOS per (station, lead): y_fut ~ a + b*f_rem + c*delta, Student-t residual scale.

    A row dated D is predicted with coefficients fitted ONLY on rows dated <= D - gap_days (gap covers the
    42h maximum lead plus resolution), refit every `refit_days`. Returns tr with mu, sd, n_train (nan if
    fewer than min_train training days).
    """
    out = []
    for (icao, lead), g in tr.groupby(["icao", "lead_h"], sort=False):
        g = g.sort_values("dnum").reset_index(drop=True)
        ok = np.isfinite(g.y_fut.to_numpy()) & np.isfinite(g.f_rem.to_numpy())
        X = np.column_stack([np.ones(len(g)), g.f_rem.to_numpy(), g.delta.to_numpy()])
        y = g.y_fut.to_numpy()
        dn = g.dnum.to_numpy()
        mu, sd, ntr = np.full(len(g), np.nan), np.full(len(g), np.nan), np.zeros(len(g), int)
        coef, s, n, next_refit = None, np.nan, 0, -1
        for i in range(len(g)):
            if dn[i] >= next_refit:
                m = ok & (dn <= dn[i] - gap_days) & (dn > dn[i] - gap_days - max_train)
                n = int(m.sum())
                if n >= min_train:
                    coef, *_ = np.linalg.lstsq(X[m], y[m], rcond=None)
                    r = y[m] - X[m] @ coef
                    rr = r[dn[m] > dn[i] - gap_days - sd_days]
                    s = float(np.sqrt(np.mean((rr if len(rr) >= 30 else r) ** 2)))
                else:
                    coef = None
                next_refit = dn[i] + refit_days
            if coef is not None and np.isfinite(X[i]).all():
                mu[i], sd[i], ntr[i] = X[i] @ coef, max(s, 0.35), n
        g["mu"], g["sd"], g["n_train"] = mu, sd, ntr
        out.append(g)
    return pd.concat(out, ignore_index=True)


def ladder_probs(mu: float, sd: float, m_run: float, lo: np.ndarray, hi: np.ndarray, unit: str,
                 intraday: bool = True) -> np.ndarray:
    """Joint bin probabilities for final Y = max(m_run, Y_fut), Y_fut ~ t_df(mu, scale), V = floor(Y_unit+.5).

    Bin k covers whole degrees [lo_k, hi_k] in `unit`  <=>  Y_unit in [lo_k - .5, hi_k + .5).
    Bins entirely below the observed running max get exactly 0; probabilities sum to 1.
    """
    scale = sd * np.sqrt((T_DF - 2) / T_DF)
    a = unit_to_c(lo - 0.5, unit)
    b = unit_to_c(hi + 0.5, unit)
    Fa = sps.t.cdf((a - mu) / scale, T_DF)
    Fb = sps.t.cdf((b - mu) / scale, T_DF)
    p = Fb - Fa
    if intraday and np.isfinite(m_run):
        below = b <= m_run + 1e-9            # bin's upper edge at or below running max -> impossible
        contains = (a <= m_run + 1e-9) & ~below
        p = np.where(below, 0.0, np.where(contains, Fb, p))
    p = np.clip(p, 0.0, None)
    s = p.sum()
    return p / s if s > 0 else np.full(len(lo), 1.0 / len(lo))


def resolved_value(y_c: float, unit: str) -> float:
    """Whole-degree qualifying value in the market unit (round half up)."""
    return float(round_half_up(c_to_unit(y_c, unit))) if np.isfinite(y_c) else np.nan
