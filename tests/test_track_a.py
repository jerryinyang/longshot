import numpy as np
import pandas as pd

from longshot.track_a import common as C
from longshot.track_a.features import market_features


def test_bands_edges():
    b = C.band_of([0.7999, 0.80, 0.8499, 0.85, 0.90, 0.95, 0.98, 0.995, 0.996])
    assert list(b.codes) == [-1, 0, 0, 1, 2, 3, 4, 4, -1]


def test_sched_clock_uses_game_start_only_for_sports():
    s = C.sched_ts(["sports", "sports", "politics"], [100, -1, 100], [500, 500, 500])
    assert list(s) == [100.0, 500.0, 500.0]


def test_lock_split_separates_settlement_lag():
    d = 86400
    lock, pre, lag = C.lock_split([0, 0, 5 * d], [2 * d, 10 * d, 2 * d], [3 * d, 4 * d, 6 * d])
    assert np.allclose(lock, [3, 4, 1]) and np.allclose(pre, [2, 4, 0]) and np.allclose(lag, [1, 0, 1])


def test_tts_bucket():
    assert list(C.tts_bucket([-1, 0.5, 6, 30, 100, 200, 1000]).astype(str)) == ["post_sched", "<6h", "6-24h", "1-3d", "3-7d", "7-30d", ">30d"]


def test_twoway_boot_degenerate_and_sign():
    cells = pd.DataFrame(dict(event=["a", "b", "c", "d"], week=[1, 2, 3, 4], pnl=[1.0, 1, 1, 1], cost=[10.0, 10, 10, 10]))
    lo, hi, pp = C.twoway_boot(cells, "pnl", "cost", 500)
    assert abs(lo - 0.1) < 1e-9 and abs(hi - 0.1) < 1e-9 and pp == 1.0


def test_features_are_strictly_causal():
    ts = np.array([0, 100, 200, 200, 90000])
    p0 = np.array([0.95, 0.60, 0.97, 0.10, 0.99])
    sz = np.array([10.0, 20, 30, 40, 50]); tk = np.array([True, True, False, True, True])
    q_ts = np.array([200, 90000]); q_oi = np.array([0, 1])
    r = market_features(ts, p0, sz, tk, q_ts, q_oi)
    assert list(r["cumvol_sh"]) == [30.0, 70.0]           # prints at ts<200 only; maker print excluded from share volume
    assert abs(r["lo24"][0] - 0.60) < 1e-12               # the same-second 0.10 print at ts=200 must NOT be visible
    assert np.isnan(r["lo24"][1])                         # no print inside the previous 24h
    assert abs(r["lo72"][1] - (1 - 0.97)) < 1e-12         # token 1: 1 - max(p0) over prior 72h, same-ts print excluded
    assert r["n24"][0] == 2 and r["usd24"][0] == 10 * 0.95 + 20 * 0.60


def test_bands_float32_tape_prices():
    # tape prices are stored as float32: 0.90 -> 0.8999999762, 0.995 -> 0.9950000048 in float64
    b = C.band_of(np.array([0.80, 0.85, 0.90, 0.95, 0.98, 0.995, 0.7999, 0.996], dtype="float32"))
    assert list(b.codes) == [0, 1, 2, 3, 4, 4, -1, -1]
