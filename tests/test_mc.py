import numpy as np
import pandas as pd

from longshot import mc


def _bets(n_weeks=30, per_week=12, seed=0, edge=0.03):
    rng = np.random.default_rng(seed)
    rows = []
    for w in range(n_weeks):
        for e in range(per_week // 3):
            for k in range(3):
                price = 0.10
                rows.append(dict(week=w, event=f"{w}-{e}", dep_group=f"{w}", dep_kind="exclusive", dep_rank=k,
                                 price=price, fee_rate=0.0, mode="passive", q_fair=price + edge, f=0.01,
                                 cost=1.0, pnl=(9.0 if rng.random() < price + edge else -1.0)))
    return pd.DataFrame(rows)


def test_block_indices_shape_and_range():
    rng = np.random.default_rng(0)
    idx = mc._week_index_paths(20, 500, 52, 4.0, rng)
    assert idx.shape == (500, 52) and idx.min() >= 0 and idx.max() < 20
    # blocks: a majority of consecutive steps continue the previous week
    assert ((idx[:, 1:] - idx[:, :-1]) % 20 == 1).mean() > 0.6


def test_run_paths_brake_halves_losses_in_drawdown():
    R = np.array([[-0.4, -0.4]])
    out = mc.run_paths(R, np.zeros((1, 2), dtype=int))
    # week 1: 1 -> 0.6 (dd 40% >= 35% => brake on); week 2: 0.6 * (1 - 0.2) = 0.48
    assert abs(out["final"][0] - 0.48) < 1e-12 and abs(out["maxdd"][0] - 0.52) < 1e-12


def test_exclusive_bins_never_two_winners_and_kappa_zero_is_fair():
    b = _bets()
    g = b[b.week == 0].reset_index(drop=True)
    rng = np.random.default_rng(1)
    r = mc._draw_week(g, 20000, rho=0.5, kappa=0.0, rng=rng)
    # per event: 3 bins at f=0.01, win ret +9, lose -1 -> event return in {-0.03 (no win), +0.07 (one win)}
    # 4 events -> max 4 wins; never more than one win per event => returns on the lattice -0.12 + 0.10*k, k<=4
    k = np.round((r + 0.12) / 0.10, 6)
    assert np.allclose(k, np.round(k)) and k.max() <= 4
    assert abs(r.mean()) < 0.004  # kappa=0: zero edge at the entry price


def test_rho_increases_week_variance_and_edge_raises_mean():
    g = _bets()[lambda d: d.week == 0].reset_index(drop=True)
    r0 = mc._draw_week(g, 20000, 0.0, 1.0, np.random.default_rng(2))
    r6 = mc._draw_week(g, 20000, 0.6, 1.0, np.random.default_rng(2))
    assert r6.std() > r0.std() * 1.05
    assert r0.mean() > 0.02  # 12 bets * 0.01 * (0.13*9 - 0.87) = 0.036


def test_nested_strikes_are_comonotone_and_down_opposes_up():
    g = pd.DataFrame(dict(week=0, event="btc-0", dep_group="0", dep_kind=["nested", "nested", "nested_down"],
                          dep_rank=[0, 1, 0], price=[0.2, 0.05, 0.1], fee_rate=0.0, mode="passive",
                          q_fair=[0.2, 0.05, 0.1], f=[1.0, 10.0, 100.0], cost=1.0, pnl=0.0))
    r = mc._draw_week(g, 50000, 0.3, 1.0, np.random.default_rng(3))
    # decode wins from the unique stake scales: far-up win adds 10*(19+1)=+200 over lose, near-up adds 5, down adds 1000
    base = -1.0 - 10.0 - 100.0
    d = r - base
    down = d >= 999
    d2 = d - np.where(down, 1000.0, 0.0)
    far = d2 >= 199
    near = (d2 - np.where(far, 200.0, 0.0)) >= 4.9
    assert not (far & ~near).any()        # far strike touching implies near strike touching
    assert not (down & near).any()        # q_up + q_down <= 1 -> never both ends
    assert abs(near.mean() - 0.2) < 0.01 and abs(far.mean() - 0.05) < 0.005 and abs(down.mean() - 0.1) < 0.01


def test_empirical_and_parametric_summaries():
    b = _bets(edge=0.03)
    e = mc.empirical_mc(b, n_paths=2000, horizon=52)
    p = mc.parametric_mc(b, n_paths=2000, horizon=52, rho=0.3, kappa=1.0)
    for s in (e, p):
        assert 0 <= s["p_dd50"] <= 1 and 0 <= s["p_ruin"] <= 1 and s["final_median"] > 0
    worse = mc.parametric_mc(b, n_paths=2000, horizon=52, rho=0.3, kappa=0.0)
    assert worse["final_median"] < p["final_median"]
    big = mc.parametric_mc(b, n_paths=2000, horizon=52, rho=0.3, kappa=1.0, stake_scale=8.0)
    assert big["p_dd50"] > p["p_dd50"]
