import numpy as np
import pandas as pd

from longshot.probes import deadline as D
from longshot.probes import sports as S


def test_shin_sums_to_one_and_shades_longshot_more():
    odds = [1.25, 4.5]            # overround book
    p = S.devig_shin(odds)
    q = S.devig_proportional(odds)
    assert abs(p.sum() - 1) < 1e-9 and abs(q.sum() - 1) < 1e-9
    assert p[1] < q[1]            # Shin removes more margin from the long-shot
    fair = S.devig_shin([2.0, 2.0])
    assert np.allclose(fair, [0.5, 0.5])


def test_name_matching_and_flip():
    pm = pd.DataFrame([dict(market_id="1", outcomes='["Arsenal FC", "Chelsea"]', game_start_ts=1000.0),
                       dict(market_id="2", outcomes='["Team Spirit", "NAVI"]', game_start_ts=5000.0)])
    oe = pd.DataFrame([dict(id="a", home="Chelsea", away="Arsenal", start_ts=1200.0),
                       dict(id="b", home="Liverpool", away="Everton", start_ts=1100.0),
                       dict(id="c", home="Spirit", away="Natus Vincere", start_ts=5000.0)])
    m = S.match_events(pm, oe)
    assert list(m.market_id) == ["1"] and m.iloc[0].odds_id == "a" and bool(m.iloc[0].flip)


def _entry(**kw):
    base = dict(condition_id="c", side=0, token="Y", comp_token="N", T=100 * 3600.0, won=1, event="e",
                category="tech", volume=1e5, question="q", tau=76 * 3600.0, lead_h=24, p_tau=0.10, p_prev=0.20,
                triggered=True)
    base.update(kw)
    return pd.DataFrame([base])


def _trades(rows):
    return pd.DataFrame(rows, columns=["condition_id", "token_id", "side", "price", "size", "timestamp"])


def test_deadline_fill_rules_through_vs_touch_and_complement():
    e = _entry()
    t_in = 80 * 3600.0
    # near rule: bid = floor(0.9*0.10) = 0.09 ; mid rule: 0.07 ; deep: 0.05
    at = _trades([("c", "Y", "SELL", 0.09, 1000.0, t_in)])
    thr = D.simulate(e, at, fill="through").set_index("rule")
    tch = D.simulate(e, at, fill="touch").set_index("rule")
    assert not thr.loc["near_0.90", "filled"] and tch.loc["near_0.90", "filled"]
    comp = _trades([("c", "N", "BUY", 0.92, 1000.0, t_in)])   # buys NO at 0.92 == sells YES at 0.08
    s = D.simulate(e, comp, fill="through").set_index("rule")
    assert s.loc["near_0.90", "filled"] and not s.loc["mid_0.75", "filled"]
    # winner pays (1-b)/b on cost
    assert abs(s.loc["near_0.90", "pnl"] / s.loc["near_0.90", "cost"] - (0.91 / 0.09)) < 1e-9


def test_deadline_no_fills_outside_window_symmetric():
    e = _entry(won=0)
    late = _trades([("c", "Y", "SELL", 0.01, 1e6, 95 * 3600.0),      # after T-6h cancel
                    ("c", "Y", "SELL", 0.01, 1e6, 70 * 3600.0)])     # before tau
    assert not D.simulate(e, late, cancel_lead_h=6.0, fill="touch").filled.any()
    s0 = D.simulate(e, late, cancel_lead_h=0.0, fill="touch")        # resting until T: late print fills
    assert s0.filled.all() and (s0.pnl == -s0.cost).all()


def test_find_entries_trigger_and_band():
    c = pd.DataFrame([dict(condition_id="c", end_date_ts=100 * 3600.0, closed_time_ts=101 * 3600.0, token_yes="Y",
                           token_no="N", winner_index=1, event_id=7, category="tech", volume=1e5, question="q")])
    px = pd.DataFrame(dict(condition_id="c", timestamp=[50 * 3600.0, 75.5 * 3600.0], price=[0.20, 0.10]))
    en = D.find_entries(c, px)
    yes = en[en.side == 0].iloc[0]
    assert yes.triggered and yes.lead_h == 24 and yes.won == 0 and abs(yes.p_tau - 0.10) < 1e-12
    assert en[en.side == 1].empty      # NO side at 0.90 is far outside the band
