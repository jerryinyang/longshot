"""FV-PTB shared core engine (phase4_model_specification.md §2): shrinkage, fee-adjusted edge,
passive/taker gates, single + joint mutually-exclusive Kelly, 3-tier caps, exit rules.

Pure functions, no I/O. Everything here is simulation math only; nothing routes orders.
"""
from __future__ import annotations

import numpy as np

EPS = 1e-6


def clip01(p):
    return np.clip(p, EPS, 1 - EPS)


def logit(p):
    p = clip01(np.asarray(p, dtype=float))
    return np.log(p / (1 - p))


def expit(x):
    return 1.0 / (1.0 + np.exp(-np.asarray(x, dtype=float)))


def shrink_logodds(p_model, p_mkt, w):
    """logit(p_shrunk) = w*logit(p_model) + (1-w)*logit(p_mkt)   (spec §2.2)."""
    return expit(w * logit(p_model) + (1 - w) * logit(p_mkt))


def shrink_linear(p_model, p_mkt, w):
    return w * np.asarray(p_model, dtype=float) + (1 - w) * np.asarray(p_mkt, dtype=float)


def shrink(p_model, p_mkt, w, mode: str = "logodds"):
    return shrink_logodds(p_model, p_mkt, w) if mode == "logodds" else shrink_linear(p_model, p_mkt, w)


def taker_fee(p, rate):
    """Per-share taker fee f(p) = r * p * (1-p); 0 on fee-free markets."""
    p = np.asarray(p, dtype=float)
    return np.asarray(rate, dtype=float) * p * (1 - p)


def ev_net(p_shrunk, p, fee=0.0):
    """Expected net ROI at execution price p (fee per share; 0 for maker)."""
    p = np.asarray(p, dtype=float)
    return (np.asarray(p_shrunk, dtype=float) - p - fee) / p


def p_bid_max(p_shrunk, delta_as=0.01, tau_maker=0.15):
    """Maximum permissible resting bid (spec §2.3)."""
    return (np.asarray(p_shrunk, dtype=float) - delta_as) / (1 + tau_maker)


def taker_ok(p_shrunk, p_ask, rate, delta_as=0.01, delta_take=0.04, tau_take=0.35):
    """Selective taker override gate (spec §2.3)."""
    f = taker_fee(p_ask, rate)
    edge = np.asarray(p_shrunk, dtype=float) - p_ask - f - delta_as
    return (edge >= delta_take) & (ev_net(p_shrunk, p_ask, f) >= tau_take)


def kelly_single(p_shrunk, p, fee=0.0, lam=0.20):
    """Shrunken fractional Kelly stake fraction for one binary contract (spec §2.4.1)."""
    p = np.asarray(p, dtype=float)
    return lam * np.maximum(0.0, (np.asarray(p_shrunk, dtype=float) - p - fee) / (1 - p))


def kelly_joint(p_hat, prices, lam=0.20, iters: int = 400):
    """Joint mutually-exclusive Kelly over K bins of one ladder (spec §2.4.2).

    max_f sum_k p_k ln(1 - sum_j f_j + f_k / price_k),  f >= 0, only bins with p_k > price_k.
    p_hat need not sum to 1 over the *selected* bins: the residual mass is the "no selected bin
    wins" state with wealth 1 - sum f. Solved by projected gradient ascent with backtracking
    (the program is concave). Returns lam * f*.
    """
    p_hat = np.asarray(p_hat, dtype=float)
    prices = np.asarray(prices, dtype=float)
    K = len(p_hat)
    sel = (p_hat > prices) & (prices > 0)
    f = np.zeros(K)
    if not sel.any():
        return f
    ph, pr = p_hat[sel], prices[sel]
    rest = max(0.0, 1.0 - ph.sum())

    def obj(x):
        s = x.sum()
        if s >= 1 - 1e-9:
            return -np.inf
        w = 1 - s + x / pr
        val = float((ph * np.log(w)).sum())
        if rest > 0:
            val += rest * np.log(1 - s)
        return val

    def grad(x):
        s = x.sum()
        w = 1 - s + x / pr
        common = -(ph / w).sum() - (rest / (1 - s) if rest > 0 else 0.0)
        return common + ph / (pr * w)

    x = np.zeros(len(ph))
    step = 0.05
    cur = obj(x)
    for _ in range(iters):
        g = grad(x)
        improved = False
        while step > 1e-10:
            nx = np.maximum(0.0, x + step * g)
            if nx.sum() < 0.999:
                nv = obj(nx)
                if nv > cur + 1e-14:
                    x, cur, improved = nx, nv, True
                    step *= 1.5
                    break
            step *= 0.5
        if not improved:
            break
    f[sel] = lam * x
    return f


def overshoot_eps(p_shrunk, floor=0.03, frac=0.15):
    """Default exit hysteresis eps_exit = max(floor, frac * p_shrunk) (spec §2.5.1)."""
    return np.maximum(floor, frac * np.asarray(p_shrunk, dtype=float))


SETTLEMENT_CASHOUT_PX = 0.85  # hygiene rule 3: exits at >= 0.85 are SETTLEMENT_CASHOUT, below are CONVEXITY_SWING
RECYCLE_PX = 0.96  # spec §2.5.2 capital-recycling trigger


def exit_mode(exit_px: float | None) -> str:
    """Strict exit-mode taxonomy (blueprint §3.3)."""
    if exit_px is None or (isinstance(exit_px, float) and np.isnan(exit_px)):
        return "HOLD_TO_RESOLUTION"
    return "SETTLEMENT_CASHOUT" if exit_px >= SETTLEMENT_CASHOUT_PX else "CONVEXITY_SWING"
