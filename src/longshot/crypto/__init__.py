"""Sleeve B (crypto barrier tails) — E2 replay. `simulate(params)` is the E3 entry point."""


def simulate(params=None):
    from .sim import simulate as _s
    return _s(params)
