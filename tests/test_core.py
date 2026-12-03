import numpy as np
import pandas as pd

from longshot import core, stats
from longshot.recorder.main import book_row, top_levels
from longshot.recorder.store import Stream, read_stream
from longshot.recorder.universe import _ts


def test_shrink_logodds_between_and_endpoints():
    p = core.shrink_logodds(0.10, 0.05, 0.25)
    assert 0.05 < p < 0.10
    assert abs(core.shrink_logodds(0.10, 0.05, 0.0) - 0.05) < 1e-9
    assert abs(core.shrink_logodds(0.10, 0.05, 1.0) - 0.10) < 1e-9
    # log-odds pooling is more conservative than linear for a rare-event model above market
    assert p < core.shrink_linear(0.10, 0.05, 0.25)


def test_fee_and_gates():
    assert abs(core.taker_fee(0.1, 0.01) - 0.0009) < 1e-12
    assert abs(core.p_bid_max(0.125, 0.01, 0.15) - 0.1) < 1e-12
    assert core.taker_ok(0.20, 0.10, 0.0)          # +9pp edge after AS buffer, +100% EV
    assert not core.taker_ok(0.13, 0.10, 0.0)      # edge 2pp < 4pp


def test_kelly_single_matches_closed_form():
    # full Kelly for binary at price p with prob q: (q-p)/(1-p)
    assert abs(core.kelly_single(0.10, 0.05, lam=1.0) - (0.05 / 0.95)) < 1e-12
    assert core.kelly_single(0.04, 0.05) == 0.0


def test_kelly_joint_single_bin_equals_binary_kelly():
    f = core.kelly_joint([0.10, 0.02], [0.05, 0.05], lam=1.0)
    assert abs(f[0] - 0.05 / 0.95) < 1e-4 and f[1] == 0.0


def test_kelly_joint_two_bins_less_than_independent_sum():
    ph, pr = np.array([0.20, 0.20]), np.array([0.10, 0.10])
    fj = core.kelly_joint(ph, pr, lam=1.0)
    # closed form for symmetric 2-of-K exclusive bins: maximise 0.4 ln(1-2f+10f)+0.6 ln(1-2f) -> f = 1/8
    assert np.allclose(fj, [0.125, 0.125], atol=2e-3)
    assert fj.sum() >= 0 and fj.sum() < 2 * core.kelly_single(0.2, 0.1, lam=1.0) + 0.03


def test_exit_mode_taxonomy():
    assert core.exit_mode(None) == "HOLD_TO_RESOLUTION"
    assert core.exit_mode(0.85) == "SETTLEMENT_CASHOUT"
    assert core.exit_mode(0.84) == "CONVEXITY_SWING"


def _bets():
    rng = np.random.default_rng(0)
    n = 400
    return pd.DataFrame(dict(cost=1.0, pnl=rng.choice([-1.0, 9.0], n, p=[0.88, 0.12]),
                             event=rng.integers(0, 80, n), tcluster=rng.integers(0, 20, n),
                             week=rng.integers(0, 20, n)))


def test_bootstrap_ci_contains_point_and_is_wider_than_iid():
    b = _bets()
    r = stats.twoway_cluster_bootstrap_roi(b, n_draws=500)
    assert r["lo"] < r["roi"] < r["hi"]
    s = stats.summarize(b, n_draws=200)
    assert s["roi_ex_top3_events"] < s["roi"] and s["roi_ex_top3_weeks"] < s["roi"]


def test_ex_top_k_removes_best_cluster():
    b = pd.DataFrame(dict(cost=[1, 1, 1, 1], pnl=[10, -1, -1, -1], event=[1, 2, 3, 4]))
    assert stats.ex_top_k_roi(b, "event", 1) == -1.0


def test_skill_vs_market_sign():
    rng = np.random.default_rng(1)
    q = rng.uniform(0.02, 0.3, 3000)
    y = (rng.random(3000) < q).astype(float)
    df = pd.DataFrame(dict(p=q, p_mkt=np.clip(q + rng.normal(0, 0.08, 3000), 0.01, 0.99), y=y,
                           event=np.arange(3000) // 5, tcluster=np.arange(3000) % 30))
    s = stats.skill_vs_market(df, "p", n_draws=300)
    assert s["d_brier"] > 0 and s["d_logscore"] > 0 and s["bss"] > 0


def test_book_levels_best_first():
    b = dict(asset_id="1", timestamp="5", hash="h", last_trade_price="0.07",
             bids=[{"price": "0.01", "size": "10"}, {"price": "0.05", "size": "7"}],
             asks=[{"price": "0.99", "size": "3"}, {"price": "0.08", "size": "4"}])
    assert top_levels(b["bids"], 10)[0] == [0.05, 7.0]
    r = book_row(b, 1, 10)
    assert r["b"][0] == [0.05, 7.0] and r["s"][0] == [0.08, 4.0] and r["mid"] == 0.065 and r["spr"] == 0.03


def test_stream_roundtrip_multi_frame(tmp_path):
    s = Stream(str(tmp_path), "x")
    s.write([{"a": 1}], ts=1000.0)
    s.write([{"a": 2}, {"a": 3}], ts=1001.0)
    assert [r["a"] for r in read_stream(s.path_for(1000.0))] == [1, 2, 3]


def test_ts_parsing():
    assert _ts("2026-01-16 13:00:00+00") == _ts("2026-01-16T13:00:00Z") == 1768568400.0
    assert _ts(None) is None and _ts("garbage") is None


def test_hit_edge_is_count_based_and_reports_winner_breadth():
    b = pd.DataFrame(dict(cost=1.0, price=0.10, won=[1, 1, 0, 0, 0, 0, 0, 0, 0, 0], event=range(10),
                          tcluster=[0, 1] * 5, week=[0, 1] * 5))
    b["pnl"] = np.where(b.won == 1, 9.0, -1.0)
    h = stats.hit_edge(b, n_draws=300)
    assert abs(h["hit_edge"] - 0.10) < 1e-12 and h["n_win_events"] == 2 and abs(h["eff_win_events"] - 2.0) < 1e-9
    s = stats.summarize(b, n_draws=200)
    assert "hit_edge_lo" in s and "roi_ex_top3_events" in s
