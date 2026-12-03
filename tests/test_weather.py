import numpy as np

from longshot import core
from longshot.weather import model as M
from longshot.weather.ladders import obs_date, parse_bin, rule_family, station_of
from longshot.weather.pull_obs import parse_temp
from longshot.weather.sim import kelly_joint_fast


def test_parse_bin_variants():
    assert parse_bin("9°C") == (9.0, 9.0, "C")
    assert parse_bin("-5°C") == (-5.0, -5.0, "C")
    assert parse_bin("84-85°F") == (84.0, 85.0, "F")
    assert parse_bin("-3--2°F") == (-3.0, -2.0, "F")
    assert parse_bin("70–71 °F") == (70.0, 71.0, "F")
    lo, hi, u = parse_bin("4°C or below")
    assert np.isneginf(lo) and hi == 4.0 and u == "C"
    lo, hi, u = parse_bin("98°F or higher")
    assert lo == 98.0 and np.isposinf(hi) and u == "F"
    assert parse_bin("nonsense") is None


def test_rule_station_date():
    assert rule_family("... hourly temperature remark ...") == "metar"
    assert rule_family("see https://www.weather.gov/wrh/timeseries?site=ksea") == "noaa"
    assert station_of("https://www.weather.gov/wrh/timeseries?site=ksea", "") == "KSEA"
    assert station_of("https://www.wunderground.com/history/daily/gb/london/EGLC", "") == "EGLC"
    assert str(obs_date("highest-temperature-in-nyc-on-december-31-2025", "", "2026-01-01T00:00:00Z")) == "2025-12-31"


def test_metar_temp_parse():
    assert parse_temp("KLGA 300051Z 18009KT 10SM BKN160 12/03 A2999 RMK AO2 SLP154 T01170028") == (11.7, 12.0)
    t10, tb = parse_temp("METAR RKSI 030800Z 30009KT CAVOK M09/M14 Q1022 NOSIG")
    assert np.isnan(t10) and tb == -9.0
    assert parse_temp("X 010000Z 00000KT M01/M05 RMK T10171022")[0] == -1.7


def test_rounding_rule_examples_from_market_text():
    # 13.9C->14, 17.4->17, 16.5->17, -1.7->-2, -8.5->-8 ; 18.3C->65F, 17.8C->64F, 19C->66F, -22.5C->-8F
    for c, v in [(13.9, 14), (17.4, 17), (16.5, 17), (-1.7, -2), (-8.5, -8)]:
        assert M.resolved_value(c, "C") == v
    for c, v in [(18.3, 65), (17.8, 64), (19.0, 66), (-22.5, -8)]:
        assert M.resolved_value(c, "F") == v


def test_ladder_probs_sum_and_truncation():
    lo = np.array([-np.inf, 10, 11, 12, 13])
    hi = np.array([9, 10, 11, 12, np.inf])
    p = M.ladder_probs(11.2, 1.0, np.nan, lo, hi, "C")
    assert abs(p.sum() - 1) < 1e-9 and p.argmax() == 2
    q = M.ladder_probs(11.2, 1.0, 11.6, lo, hi, "C")   # running max 11.6C -> value already >= 12
    assert q[0] == 0 and q[1] == 0 and q[2] == 0 and abs(q.sum() - 1) < 1e-9
    f = M.ladder_probs(20.0, 1.0, np.nan, np.array([-np.inf, 68, 70]), np.array([67, 69, np.inf]), "F")
    assert abs(f.sum() - 1) < 1e-9 and f.argmax() == 1  # 20C = 68F


def test_kelly_joint_fast_matches_core():
    rng = np.random.default_rng(3)
    for _ in range(20):
        k = rng.integers(1, 4)
        pr = rng.uniform(0.06, 0.24, k)
        ph = pr * rng.uniform(0.8, 2.0, k)
        ph = np.minimum(ph, 0.9 / k)
        a = kelly_joint_fast(ph, pr, 1.0)
        b = core.kelly_joint(ph, pr, lam=1.0, iters=3000)
        assert np.allclose(a, b, atol=4e-3), (ph, pr, a, b)
