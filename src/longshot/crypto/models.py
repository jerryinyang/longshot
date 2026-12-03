"""Sleeve B fair-value math: barrier / digital closed forms, Student-t first-passage table, HAR-RV.

All probabilities are for the *YES-up* primitive events:
  terminal_up(b, s)  = P(S_T > K)            touch_up(b, s) = P(max_{0..T} S_t >= K)
with b = ln(K / S_0) (signed) and s = sigma * sqrt(T) (total vol to expiry). "Down" events use symmetry
on -b with the opposite drift sign. Drift is the driftless-price (martingale) drift mu = -sigma^2/2.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import norm

YEAR = 365.0 * 86400.0


# ---------------- closed forms (GBM, continuous monitoring) ----------------

def terminal_above(b, s):
    """P(S_T > K) for martingale GBM: Phi(-(b + s^2/2)/s)."""
    b, s = np.asarray(b, float), np.maximum(np.asarray(s, float), 1e-9)
    return norm.cdf(-(b + 0.5 * s * s) / s)


def terminal_below(b, s):
    return 1.0 - terminal_above(b, s)


def touch_up(b, s):
    """P(max S >= K), K >= S0 (b >= 0). Reflection with drift mu=-sigma^2/2:
    Phi((-b - s^2/2)/s) + exp(-b) * Phi((-b + s^2/2)/s). b <= 0 -> 1."""
    b, s = np.asarray(b, float), np.maximum(np.asarray(s, float), 1e-9)
    p = norm.cdf((-b - 0.5 * s * s) / s) + np.exp(-b) * norm.cdf((-b + 0.5 * s * s) / s)
    return np.where(b <= 0, 1.0, np.clip(p, 0.0, 1.0))


def touch_down(b, s):
    """P(min S <= K), K <= S0 (b <= 0). With a = -b >= 0 and drift -sigma^2/2 (downward helps):
    Phi((-a + s^2/2)/s) + exp(a) * Phi((-a - s^2/2)/s). b >= 0 -> 1."""
    b, s = np.asarray(b, float), np.maximum(np.asarray(s, float), 1e-9)
    a = -b
    p = norm.cdf((-a + 0.5 * s * s) / s) + np.exp(np.minimum(a, 50)) * norm.cdf((-a - 0.5 * s * s) / s)
    return np.where(b >= 0, 1.0, np.clip(p, 0.0, 1.0))


def prob_yes_gbm(payoff, direction, b, s):
    """Vectorised P(YES) under GBM. payoff array of 'TOUCH'/'TERMINAL', direction +1/-1."""
    payoff, direction = np.asarray(payoff), np.asarray(direction)
    out = np.where(payoff == "TOUCH",
                   np.where(direction > 0, touch_up(b, s), touch_down(b, s)),
                   np.where(direction > 0, terminal_above(b, s), terminal_below(b, s)))
    return out


# ---------------- Student-t fat-tail Monte Carlo table ----------------

class TTable:
    """First-passage / terminal exceedance probabilities for a driftless random walk with iid
    variance-normalised Student-t(nu) hourly log-returns (discrete hourly monitoring of the running
    extreme; hourly high/low of 1m candles is approximated by the hourly close path, bias-corrected
    with the Broadie-Glasserman-Kou continuity shift 0.5826*sigma*sqrt(dt)).

    Table: P(max_{k<=n} X_k >= d * sqrt(n)) and P(X_n > d * sqrt(n)) for unit-variance steps, on a grid of
    standardised distance d and step counts n. By symmetry of t the same table serves down events.
    """
    D = np.concatenate([np.arange(0, 3.0, 0.05), np.arange(3.0, 6.01, 0.25)])
    N = np.array([1, 2, 3, 6, 12, 24, 36, 48, 72, 96, 120, 168, 240, 336, 504, 672, 744])

    def __init__(self, nu: float = 4.0, paths: int = 200_000, seed: int = 11):
        self.nu = nu
        rng = np.random.default_rng(seed)
        nmax = int(self.N.max())
        touch = np.zeros((len(self.N), len(self.D)))
        term = np.zeros((len(self.N), len(self.D)))
        chunk = 20_000
        scale = np.sqrt((nu - 2) / nu)
        done = 0
        while done < paths:
            x = rng.standard_t(nu, size=(chunk, nmax)).astype(np.float32) * scale
            np.cumsum(x, axis=1, out=x)
            m = np.maximum.accumulate(x, axis=1)
            for i, n in enumerate(self.N):
                thr = self.D * np.sqrt(n)
                mx = np.sort(m[:, n - 1])
                tx = np.sort(x[:, n - 1])
                touch[i] += chunk - np.searchsorted(mx, thr, side="left")
                term[i] += chunk - np.searchsorted(tx, thr, side="right")
            done += chunk
        self.touch = touch / done
        self.term = term / done

    def _interp(self, tab, d, n):
        d = np.clip(np.asarray(d, float), 0, self.D[-1])
        n = np.clip(np.asarray(n, float), self.N[0], self.N[-1])
        ln = np.log(self.N)
        i = np.clip(np.searchsorted(ln, np.log(n), side="right") - 1, 0, len(ln) - 2)
        wn = (np.log(n) - ln[i]) / (ln[i + 1] - ln[i])
        j = np.clip(np.searchsorted(self.D, d, side="right") - 1, 0, len(self.D) - 2)
        wd = (d - self.D[j]) / (self.D[j + 1] - self.D[j])
        v = (tab[i, j] * (1 - wn) * (1 - wd) + tab[i + 1, j] * wn * (1 - wd)
             + tab[i, j + 1] * (1 - wn) * wd + tab[i + 1, j + 1] * wn * wd)
        return v

    def prob_yes(self, payoff, direction, b, sigma_h, n_hours):
        """b = ln(K/S0) signed; sigma_h = per-hour vol forecast; n_hours = hours to expiry."""
        payoff, direction = np.asarray(payoff), np.asarray(direction)
        b = np.asarray(b, float)
        sigma_h = np.maximum(np.asarray(sigma_h, float), 1e-9)
        n = np.maximum(np.asarray(n_hours, float), 1.0)
        dist = b * direction  # distance in the YES direction (>0 = out of the money)
        is_touch = payoff == "TOUCH"
        # continuity correction: 1m-candle extremes are (nearly) continuously monitored
        d_touch = np.maximum(dist - 0.5826 * sigma_h, 0.0) / (sigma_h * np.sqrt(n))
        d_term = dist / (sigma_h * np.sqrt(n))
        p_touch = np.where(dist <= 0, 1.0, self._interp(self.touch, d_touch, n))
        ad = np.abs(d_term)
        pt = self._interp(self.term, ad, n)
        p_term = np.where(d_term >= 0, pt, 1.0 - pt)
        return np.where(is_touch, p_touch, p_term)


# ---------------- HAR-RV (point-in-time, expanding window) ----------------

def har_forecast(rv_daily: np.ndarray, horizons=(1, 3, 7, 14, 28), min_train: int = 60, refit_every: int = 7):
    """Direct HAR-RV forecasts of mean daily variance over each horizon.

    rv_daily[i] = realised variance of completed UTC day i. Returns fc[h][i] = forecast made at the END
    of day i (using days <= i only) of mean daily RV over days i+1..i+h. Coefficients are re-estimated
    every `refit_every` days on an expanding window whose targets are fully realised by day i
    (no lookahead). Log-HAR (regress log mean RV on log RV_d, RV_w, RV_m) with a Jensen bias factor.
    """
    rv = np.asarray(rv_daily, float)
    n = len(rv)
    lrv = np.log(np.maximum(rv, 1e-12))
    cs = np.concatenate([[0.0], np.cumsum(rv)])

    def mean_back(i, k):  # mean rv over days i-k+1..i
        lo = np.maximum(i - k + 1, 0)
        return (cs[i + 1] - cs[lo]) / (i + 1 - lo)

    idx = np.arange(n)
    X = np.column_stack([np.ones(n), lrv, np.log(np.maximum(mean_back(idx, 7), 1e-12)),
                         np.log(np.maximum(mean_back(idx, 30), 1e-12))])
    out = {}
    for h in horizons:
        y = np.full(n, np.nan)
        valid = idx + h < n
        y[valid] = np.log(np.maximum((cs[idx[valid] + h + 1] - cs[idx[valid] + 1]) / h, 1e-12))
        fc = np.full(n, np.nan)
        beta, bias = None, 1.0
        for i in range(n):
            if i >= min_train + h and (beta is None or i % refit_every == 0):
                tr = np.arange(29, i - h + 1)  # targets realised by day i
                if len(tr) >= min_train:
                    beta, *_ = np.linalg.lstsq(X[tr], y[tr], rcond=None)
                    res = y[tr] - X[tr] @ beta
                    bias = float(np.exp(0.5 * res.var()))
            if beta is not None:
                fc[i] = np.exp(X[i] @ beta) * bias
            elif i >= 29:
                fc[i] = mean_back(i, 30)  # warm-up fallback: trailing 30d mean RV
        out[h] = fc
    return out


def interp_horizon(fcs: dict, i, h_days):
    """Interpolate HAR mean-daily-variance forecasts (made at end of day index i) to horizon h_days."""
    hs = np.array(sorted(fcs))
    h = np.clip(np.asarray(h_days, float), hs[0], hs[-1])
    j = np.clip(np.searchsorted(hs, h, side="right") - 1, 0, len(hs) - 2)
    w = (h - hs[j]) / (hs[j + 1] - hs[j])
    stack = np.stack([fcs[k] for k in hs])  # (H, n)
    i = np.asarray(i)
    return stack[j, i] * (1 - w) + stack[j + 1, i] * w
