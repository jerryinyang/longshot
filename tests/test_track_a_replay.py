"""Rule 3 / rule 9 unit tests for the A1 replay: decisions read ts < t0 only, fills read ts > t0 only,
passive fills need strictly-through flow."""
import numpy as np

from longshot.track_a import replay as R

P = dict(R.DEFAULTS)


def _tape(extra_ts=(), extra_p0=(), extra_hb=()):
    ts = np.array([10, 20, 30, 40] + list(extra_ts)); p0 = np.array([0.93, 0.95, 0.94, 0.95] + list(extra_p0))
    sz = np.full(len(ts), 100.0); hb0 = np.array([True, False, True, False] + list(extra_hb))
    return ts, p0, sz, hb0


def test_decision_ignores_prints_at_or_after_t0():
    grid = np.array([50])
    a = R.decide_market(*_tape(), grid, P)
    b = R.decide_market(*_tape([50, 60], [0.20, 0.10], [True, False]), grid, P)   # crash exactly at t0 and after
    for k in ("fav", "last", "bidF", "askF", "loF", "cumvol"):
        assert np.allclose(a[k], b[k], equal_nan=True), k
    assert a["fav"][0] == 0 and abs(a["bidF"][0] - 0.94) < 1e-12 and abs(a["askF"][0] - 0.95) < 1e-12
    assert abs(a["loF"][0] - 0.93) < 1e-12 and a["cumvol"][0] == 400.0


def test_favorite_token_1_uses_complement_book():
    ts = np.array([10, 20]); p0 = np.array([0.06, 0.04]); sz = np.array([5.0, 5.0]); hb0 = np.array([False, True])
    s = R.decide_market(ts, p0, sz, hb0, np.array([30]), P)
    assert s["fav"][0] == 1 and abs(s["bidF"][0] - 0.94) < 1e-12 and abs(s["askF"][0] - 0.96) < 1e-12


def test_fills_only_after_t0_and_strictly_through():
    ts = np.array([100, 100, 110, 120, 130]); p0 = np.array([0.90, 0.90, 0.94, 0.93, 0.92])
    sz = np.array([1000.0, 1000.0, 50.0, 70.0, 30.0]); hb0 = np.array([True, True, True, True, False])
    # passive bid at 0.94 placed at t0=100: prints AT t0 are ignored; 0.94 is at-touch (weight 0); 0.93 is through
    v, px, t = R.fills_after(ts, p0, sz, hb0, 0, 100, 200, 0.94, True, 0.0)
    assert v == 70.0 and px == 0.94 and t == 120
    v2, _, _ = R.fills_after(ts, p0, sz, hb0, 0, 100, 200, 0.94, True, 0.5)
    assert v2 == 70.0 + 25.0
    # the 0.92 print is ask-side flow: it can never fill a resting bid
    v3, _, _ = R.fills_after(ts, p0, sz, hb0, 0, 125, 200, 0.94, True, 0.0)
    assert v3 == 0.0
    # taker: only ask-side prints at/below the limit
    v4, vw, t4 = R.fills_after(ts, p0, sz, hb0, 0, 100, 200, 0.925, False, 0.0)
    assert v4 == 30.0 and abs(vw - 0.92) < 1e-12 and t4 == 130
