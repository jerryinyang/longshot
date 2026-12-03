"""Track A (almost-surebets / synthetic parlays) shared definitions. Read-only research code: no order routing.

Clock conventions (plan_v2_pivot §3 rule 1):
  sched_ts   EX-ANTE scheduled clock used for every stratification / gate: gameStartTime for sports & esports
             markets that have one (the outcome starts being decided there), otherwise the scheduled endDate.
  closed_ts  REALISED Gamma closedTime (resolution). Used ONLY for capital-velocity accounting (lock days),
             never as an ex-ante feature.
  lock = closed_ts - entry_ts, split into pre_end = time before min(end_date, closed) and settle_lag = the rest
  (post-endDate UMA proposal/liveness/dispute time). Markets resolved before endDate have settle_lag = 0.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

DATA = "/srv/longshot-data/track_a"
OUT = DATA + "/out"
BANDS = [0.80, 0.85, 0.90, 0.95, 0.98, 0.995]
BAND_LABELS = ["80-85c", "85-90c", "90-95c", "95-98c", "98-99.5c"]
TTS_EDGES = [-np.inf, 0, 6, 24, 72, 168, 720, np.inf]
TTS_LABELS = ["post_sched", "<6h", "6-24h", "1-3d", "3-7d", "7-30d", ">30d"]
WEEK = 7 * 86400


def band_of(price) -> pd.Categorical:
    """Granular favorite bands; the top band is closed on the right (98c <= p <= 99.5c)."""
    # tape prices are float32 (0.90 -> 0.8999999762 in float64): snap to the 1e-4 price grid before banding
    p = np.round(np.asarray(price, dtype="float64"), 4)
    idx = np.searchsorted(BANDS, p, side="right") - 1
    idx = np.where(np.isclose(p, BANDS[-1]) | ((p > BANDS[-2]) & (p <= BANDS[-1] + 1e-12)), len(BAND_LABELS) - 1, idx)
    ok = (p >= BANDS[0] - 1e-12) & (p <= BANDS[-1] + 1e-12)
    codes = np.where(ok, idx, -1)
    return pd.Categorical.from_codes(codes, BAND_LABELS, ordered=True)


def sched_ts(category, game_start_ts, end_date_ts):
    cat = np.asarray(category)
    gs = np.asarray(game_start_ts, "float64")
    ed = np.asarray(end_date_ts, "float64")
    use_gs = np.isin(cat, ["sports", "esports"]) & (gs > 0)
    out = np.where(use_gs, gs, ed)
    return np.where(out > 0, out, np.nan)


def tts_bucket(hours) -> pd.Categorical:
    h = np.asarray(hours, float)
    codes = np.searchsorted(TTS_EDGES, h, side="right") - 1
    codes = np.where(np.isfinite(h), np.clip(codes, 0, len(TTS_LABELS) - 1), -1)
    return pd.Categorical.from_codes(codes, TTS_LABELS, ordered=True)


def lock_split(entry_ts, end_date_ts, closed_ts):
    """(lock_days, pre_end_days, settle_lag_days). Capital is released at the realised resolution time."""
    t = np.asarray(entry_ts, "float64")
    cl = np.asarray(closed_ts, "float64")
    ed = np.asarray(end_date_ts, "float64")
    ed = np.where(ed > 0, ed, cl)
    cut = np.minimum(ed, cl)
    lock = np.maximum(cl - t, 0.0)
    pre = np.clip(cut - t, 0.0, None)
    pre = np.minimum(pre, lock)
    return lock / 86400, pre / 86400, (lock - pre) / 86400


def twoway_boot(cells: pd.DataFrame, num: str, den: str, n_draws: int = 2000, seed: int = 7,
                scale: float = 1.0, ev: str = "event", wk: str = "week") -> tuple[float, float, float]:
    """Owen pigeonhole bootstrap of a ratio sum(num)/sum(den) over (canonical_event x settlement_week) cells.

    `cells` holds one row per (event, week) with additive sums. Returns (lo, hi, P(ratio>0))."""
    if len(cells) == 0:
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    ec, eu = pd.factorize(cells[ev]); tc, tu = pd.factorize(cells[wk])
    ne, nt = len(eu), len(tu)
    a, b = cells[num].to_numpy(float), cells[den].to_numpy(float)
    we = rng.multinomial(ne, np.full(ne, 1 / ne), n_draws)      # (draws, ne)
    wt = rng.multinomial(nt, np.full(nt, 1 / nt), n_draws)
    w = we[:, ec] * wt[:, tc]
    d = (w * b).sum(1)
    r = np.where(d > 0, (w * a).sum(1) / np.where(d > 0, d, 1), np.nan) * scale
    r = r[np.isfinite(r)]
    if not len(r):
        return np.nan, np.nan, np.nan
    return float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5)), float((r > 0).mean())


# ---- ex-ante market-type classifier (question text + category only; no outcome, no realised clock) -------------
import re

_RX = [
    ("sports_game", None),
    ("price_path", re.compile(r"\bhit\b|\breach|dip to|↑|↓|\babove\b|\bbelow\b|closes? (at|above|below|week)|price (of|on)|\bFDV\b|market cap|"
                              r"largest company|up or down|all[- ]time high|\bATH\b|\(CL\)|\(SI\)|\(GC\)|\bWTI\b|treasury yield|"
                              r"\bbetween \$|greater than \$|less than \$", re.I)),
    ("measured_count", re.compile(r"tweets|# ?of|views|temperature|°|box office|subscribers|inches|tornado|hurricane|app store|netflix|spotify|"
                                  r"grossing|how many|how much|rotten tomatoes|\bGDP\b|inflation|jobs|unemployment|\bCPI\b|earnings|"
                                  r"mindshare|arena|best ai|top ai|ai model|streams|rank", re.I)),
    ("vote_margin_bin", re.compile(r"margin|vote share|% of (the )?vote|turnout|seats|\d+\s?[-–]\s?\d+%|popular vote", re.I)),
    ("mention", re.compile(r"\bsay\b|\bsaid\b|mention|\bword\b", re.I)),
    ("deadline_event", re.compile(r"\bby\b|\bbefore\b|by\.\.\.|\bin 20\d\d\b|\bon (january|february|march|april|may|june|july|august|september|"
                                  r"october|november|december)\b|\bthis (week|month)\b|\bby end of\b|\buntil\b", re.I)),
]


def market_type(question, category) -> str:
    """First-match ex-ante structural type. `price_path`/`measured_count` are continuously observed processes that can
    cross a threshold at any time; `deadline_event` is a discrete event with a date; the rest is `discrete_other`."""
    if category in ("sports", "esports"):
        return "sports_game"
    if category in ("crypto_updown",):
        return "price_path"
    q = question or ""
    for name, rx in _RX[1:]:
        if rx.search(q):
            return name
    if category == "crypto_other":
        return "price_path"
    if category == "weather":
        return "measured_count"
    return "discrete_other"
