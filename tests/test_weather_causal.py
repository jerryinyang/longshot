"""Anti-regression rule 3: the E1 taker gate must read only information available at t0 (c.ask), while fills
read prints strictly after t0. Changing the future tape may change fills, never which orders are sent."""
import numpy as np
import pandas as pd

from longshot.weather import sim

T0, END = 1_000_000, 1_000_000 + 6 * 3600


def _fixture(tmp_path, name, future_ask_px, ask_t0):
    root = tmp_path / name
    root.mkdir()
    c = pd.DataFrame([dict(
        ts=T0, event_id="ev1", lead_h=6, bin_order=0, bin_idx=0, end_ts=END, p_model=0.60, p_emos=0.60, p_mkt=0.15,
        fee_rate=0.0, tick=0.01, n_train=50, vol_before=1e6, ladder_usd_before=1e6, truth_ok=True, bid=0.10,
        ask=ask_t0, tcluster="c1", y=1, event="ev1", week="2026-W01", city="X", region="R", date="2026-01-01",
        fam="metar", market_id="m1", lo=0.0, hi=1.0, last=0.15)])
    c.to_parquet(root / "candidates.parquet")
    # tape: one ask-side print before t0 (at ask_t0), then future ask-side prints at future_ask_px
    ts = np.array([T0 - 60, T0 + 60, T0 + 120], "int64")
    px = np.array([ask_t0, future_ask_px, future_ask_px])
    np.savez(root / "tape.npz", ts=ts, px=px, sz=np.array([500.0, 5000.0, 5000.0]),
             sell=np.array([False, False, False]), off=np.array([0, 3]))
    return str(root)


def _orders(root, **kw):
    sim._CACHE.clear()
    return sim.simulate(dict(exec_mode="taker", **kw), root=root)


def test_taker_gate_ignores_future_prints(tmp_path):
    # ask known at t0 is 0.40 (outside the 6-24c band, no edge at tau): no order may be sent,
    # even though the *future* tape prints a bargain at 0.10.
    r = _orders(_fixture(tmp_path, "cheap_future", future_ask_px=0.10, ask_t0=0.40))
    assert len(r) == 0 or not r.filled.any()


def test_taker_gate_same_decision_for_any_future(tmp_path):
    # ask known at t0 is 0.12 (in band, large edge): the order decision must be identical whatever prints later.
    a = _orders(_fixture(tmp_path, "fut_a", future_ask_px=0.12, ask_t0=0.12))
    b = _orders(_fixture(tmp_path, "fut_b", future_ask_px=0.90, ask_t0=0.12))
    assert len(a) == 1 and len(b) == 1                      # an order is sent in both worlds
    assert a.filled.iloc[0] and not b.filled.iloc[0]        # limit at ask(t0)+slip: fills only if the tape trades there
    assert abs(a.price.iloc[0] - 0.12) < 1e-9
