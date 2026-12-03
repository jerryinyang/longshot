"""E4a — Sleeve C1 sharp-consensus sports probe: devig, market matching, dislocation measurement.

Sharp odds (Pinnacle / Betfair Exchange) arrive via the recorder's `sharp_odds` stream, which is only
populated when ODDS_API_KEY is configured on the server. Everything here is analysis of recorded data.
"""
from __future__ import annotations

import re
import unicodedata

import numpy as np
import pandas as pd
from scipy.optimize import brentq


def devig_shin(decimal_odds) -> np.ndarray:
    """Shin (1993) devig: true probabilities from bookmaker decimal odds (handles favourite-longshot skew
    better than proportional normalisation — the margin is loaded onto long-shots)."""
    pi = 1.0 / np.asarray(decimal_odds, dtype=float)
    B = pi.sum()
    if B <= 1.0 + 1e-12:
        return pi / B

    def p_of(z):
        return (np.sqrt(z * z + 4 * (1 - z) * pi * pi / B) - z) / (2 * (1 - z))

    z = brentq(lambda z: p_of(z).sum() - 1.0, 0.0, 0.5)
    return p_of(z)


def devig_proportional(decimal_odds) -> np.ndarray:
    pi = 1.0 / np.asarray(decimal_odds, dtype=float)
    return pi / pi.sum()


_STOP = {"fc", "cf", "sc", "afc", "the", "club", "team", "esports", "gaming", "de", "ac", "bc", "bk", "u21", "u23"}


def norm_name(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    toks = [t for t in re.sub(r"[^a-z0-9 ]", " ", s).split() if t not in _STOP]
    return " ".join(toks)


def name_sim(a: str, b: str) -> float:
    """Token-set Jaccard with containment bonus; 1.0 for identical normalised names."""
    ta, tb = set(norm_name(a).split()), set(norm_name(b).split())
    if not ta or not tb:
        return 0.0
    j = len(ta & tb) / len(ta | tb)
    return max(j, 0.9 if ta <= tb or tb <= ta else 0.0)


def match_events(poly_mkts: pd.DataFrame, odds_events: pd.DataFrame, max_start_gap_s: float = 3 * 3600,
                 min_sim: float = 0.6) -> pd.DataFrame:
    """Match Polymarket binary moneylines to sharp-book events on both team names + start time.

    poly_mkts: market_id, outcomes (JSON list of 2 names), game_start_ts
    odds_events: id, home, away, start_ts
    Returns market_id, odds_id, flip (True if Polymarket outcome[0] == away), sim.
    Ambiguous matches (second-best within 0.1) are dropped rather than guessed.
    """
    import json
    out = []
    oe = odds_events.sort_values("start_ts")
    st = oe.start_ts.to_numpy()
    for m in poly_mkts.itertuples():
        o = json.loads(m.outcomes) if isinstance(m.outcomes, str) else list(m.outcomes)
        if len(o) != 2 or not np.isfinite(m.game_start_ts):
            continue
        lo, hi = np.searchsorted(st, m.game_start_ts - max_start_gap_s), np.searchsorted(st, m.game_start_ts + max_start_gap_s)
        best = []
        for e in oe.iloc[lo:hi].itertuples():
            s_dir = min(name_sim(o[0], e.home), name_sim(o[1], e.away))
            s_flip = min(name_sim(o[0], e.away), name_sim(o[1], e.home))
            best.append((max(s_dir, s_flip), s_flip > s_dir, e.id))
        best.sort(reverse=True)
        if best and best[0][0] >= min_sim and (len(best) == 1 or best[0][0] - best[1][0] >= 0.1):
            out.append(dict(market_id=m.market_id, odds_id=best[0][2], flip=best[0][1], sim=best[0][0]))
    return pd.DataFrame(out)
