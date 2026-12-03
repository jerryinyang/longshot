import numpy as np
import pandas as pd

from longshot import shadow as S


def _pr(rows):
    return pd.DataFrame(rows, columns=["timestamp", "px_x", "size"])


def test_queue_consumed_before_us_at_touch():
    f = S.fill_order(0.10, 100, 250, _pr([(1, 0.10, 200), (2, 0.10, 100), (3, 0.11, 999)]))
    # 200 eats queue (50 left), next 100: 50 queue + 50 us; print above bid ignored
    assert f["filled"] == 50 and f["t_fill"] == 2 and abs(f["fill_frac"] - 0.5) < 1e-12


def test_sweep_through_fills_everything():
    f = S.fill_order(0.10, 100, 1e9, _pr([(5, 0.09, 1)]))
    assert f["filled"] == 100 and f["t_fill"] == 5


def test_no_prints_no_fill():
    f = S.fill_order(0.10, 100, 0, _pr([]))
    assert f["filled"] == 0 and f["t_fill"] is None


def test_x_equivalent_prints_uses_complement_buys_only():
    tr = pd.DataFrame(dict(token_id=["X", "X", "C", "C"], side=["SELL", "BUY", "BUY", "SELL"],
                           price=[0.08, 0.12, 0.93, 0.5], size=[10, 20, 30, 40], timestamp=[4, 3, 2, 1]))
    p = S.x_equivalent_prints(tr, "X", "C")
    assert list(p.timestamp) == [2, 4] and np.allclose(p.px_x, [0.07, 0.08]) and list(p["size"]) == [30, 10]


def test_evaluate_end_to_end_with_clv():
    orders = pd.DataFrame([dict(order_id=1, token="X", comp_token="C", condition_id="m", t_place=1000.0,
                                t_cancel=9000.0, price=0.10, size=100.0),
                           dict(order_id=2, token="X", comp_token="C", condition_id="m", t_place=1000.0,
                                t_cancel=9000.0, price=0.05, size=100.0)])
    books = {"X": [(999_000, [[0.10, 40.0], [0.09, 10.0]])]}
    trades = pd.DataFrame(dict(condition_id="m", token_id=["X", "X"], side=["SELL", "SELL"], price=[0.10, 0.10],
                               size=[40.0, 60.0], timestamp=[2000, 3000], transaction_hash=["a", "b"]))
    snaps = pd.DataFrame(dict(token="X", t=[(3000 + 3600) * 1000 - 5, (1000 + 3600) * 1000 - 5], mid=[0.13, 0.08]))
    ev = S.evaluate(orders, books, trades, snaps).set_index("order_id")
    assert ev.loc[1, "queue_ahead"] == 40 and ev.loc[1, "filled"] == 60 and ev.loc[1, "t_fill"] == 3000
    assert abs(ev.loc[1, "clv_1h"] - 0.03) < 1e-9          # forward mid 0.13 one hour after the fill
    assert ev.loc[2, "filled"] == 0 and abs(ev.loc[2, "clv_1h"] - 0.03) < 1e-9   # unfilled: mid 0.08 vs bid 0.05
    a = S.adverse_selection(ev.reset_index())
    assert set(a.is_filled) == {True, False}


def test_tape_clv_proxy_rules():
    bets = pd.DataFrame(dict(clv_key=["a", "a", "a"], ts_entry=[1000.0, 1000.0, 1000.0], price=[0.10, 0.10, 0.10],
                             end_ts=[1000.0 + 30 * 3600, 1000.0 + 3 * 3600, 1000.0 + 30 * 3600],
                             event=[1, 2, 3], tcluster=[1, 1, 2]))
    ts = np.array([900.0, 1000.0 + 1800, 1000.0 + 5 * 3600]); px = np.array([0.5, 0.12, 0.20])
    out = S.tape_clv(bets, {"a": (ts, px)})
    assert abs(out.tclv_1h[0] - 0.02) < 1e-12          # print 30 min after entry
    assert abs(out.tclv_6h[0] - 0.10) < 1e-12          # print 5h after entry
    assert np.isnan(out.tclv_24h[0])                   # last print 19h stale at t+24h
    assert np.isnan(out.tclv_6h[1])                    # horizon beyond scheduled end -> never used
    out2 = S.tape_clv(bets.assign(clv_key="zz"), {"a": (ts, px)})
    assert out2.tclv_1h.isna().all()
    assert np.isnan(S.tape_clv(bets, {"a": (np.array([900.0]), np.array([0.5]))}).tclv_1h[0])   # pre-entry print only
