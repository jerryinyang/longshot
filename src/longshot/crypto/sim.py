"""Sleeve B replay simulator on the cached decision-snapshot panel (see build.py).

    from longshot.crypto import simulate
    bets = simulate({"model": "B3", "w": 0.25, "exec_mode": "hybrid"})

SIMULATION ONLY. One row per simulated position. Entry gates use only information available at the
decision time t; fills use the forward taker tape over (t, t+12h]:
  passive : bid = floor_tick(min(bid_est + tick, p_bid_max)); filled iff a taker print traded strictly
            THROUGH the bid (min hit-bid print < bid) in the window ("through" rule = conservative queue
            haircut: prints AT our price are assumed to be consumed by the queue ahead of us).
            Size is capped at `cap_frac` x the hit-bid share volume printed in the window.
  taker   : gate on ask_est at t (spec §2.3); executes at the NEXT lift-ask print in the window, must
            still pass the gate at that executed price; pays fee rate*(p(1-p))^exp.
At most one position per (market, side). Sizing is chronological shrunken fractional Kelly on current
realised equity with the 3-tier caps, or flat stakes (`sizing="flat"`) for diagnostics.
"""
from __future__ import annotations

import heapq
import os

import numpy as np
import pandas as pd

from .. import core

DATA = os.environ.get("LONGSHOT_E2_DATA", "/srv/longshot-data/e2")
_PANEL: dict[str, pd.DataFrame] = {}

DEFAULTS = dict(
    model="B3", w=0.25, pool="logodds", tau_maker=0.20, delta_as=0.01, delta_take=0.05, tau_take=0.40,
    exec_mode="hybrid", lam=0.20, exit="hold", eps_exit=0.03, bankroll=20000.0,
    caps=dict(pos=0.015, event=0.025, week=0.04, portfolio=0.35),
    p_lo=0.02, p_hi=0.25, min_h=1.0, max_h=28.0, min_shares=10000.0, ultra_ratio=2.5,
    fill_rule="through", cap_frac=0.25, sizing="kelly", flat_usd=100.0, fee_override=None,
    payoff=None, max_stale_two_sided=False, start=None, end=None,
    panel=os.environ.get("LONGSHOT_E2_PANEL", "panel.parquet"),
)


def load_panel(name: str | None = None) -> pd.DataFrame:
    name = name or DEFAULTS["panel"]
    if name not in _PANEL:
        p = pd.read_parquet(os.path.join(DATA, name))
        p = p.sort_values(["market_id", "side", "t"], kind="stable").reset_index(drop=True)
        key = p.market_id.astype(str) + "_" + p.side.astype(str)
        p["grp"] = pd.factorize(key)[0]
        _PANEL[name] = p
    return _PANEL[name]


def fee_per_share(p, rate, exp):
    p = np.asarray(p, float)
    return np.asarray(rate, float) * np.power(np.clip(p * (1 - p), 0, None), np.asarray(exp, float))


def _floor_tick(x, tick):
    return np.floor(x / tick + 1e-9) * tick


def prepare(params: dict | None = None):
    """Vectorised gates/fills for every panel row. Returns (panel, arrays dict)."""
    P = {**DEFAULTS, **(params or {})}
    P["caps"] = {**DEFAULTS["caps"], **((params or {}).get("caps") or {})}
    d = load_panel(P["panel"])
    pm = d.p_mkt.to_numpy(float)
    p_model = d["p_" + P["model"]].to_numpy(float)
    ok_px = np.isfinite(pm) & (pm > 0) & (pm < 1) & np.isfinite(p_model)
    p_sh = np.full(len(d), np.nan)
    p_sh[ok_px] = core.shrink(p_model[ok_px], pm[ok_px], P["w"], P["pool"])
    rate = d.fee_rate.to_numpy(float) if P["fee_override"] is None else np.full(len(d), P["fee_override"][0])
    fexp = d.fee_exp.to_numpy(float) if P["fee_override"] is None else np.full(len(d), P["fee_override"][1])
    tick = d.tick.to_numpy(float)
    h = d.horizon_d.to_numpy(float)
    elig = (ok_px & (h >= P["min_h"]) & (h <= P["max_h"]) & (pm >= P["p_lo"]) & (pm <= P["p_hi"])
            & (d.cum_sz.to_numpy(float) >= P["min_shares"]) & ~d.touched.to_numpy(bool))
    if P["payoff"]:
        elig &= (d.payoff.to_numpy() == P["payoff"])
    if P["max_stale_two_sided"]:
        elig &= d.two_sided.to_numpy(bool)
    if P["start"]:
        elig &= d.t.to_numpy() >= pd.Timestamp(P["start"]).timestamp()
    if P["end"]:
        elig &= d.t.to_numpy() < pd.Timestamp(P["end"]).timestamp()
    bid_est, ask_est = d.bid_est.to_numpy(float), d.ask_est.to_numpy(float)
    # ---- passive
    pbm = core.p_bid_max(p_sh, P["delta_as"], P["tau_maker"])
    ref_bid = np.where(np.isfinite(bid_est), bid_est, pm - tick)  # no recent hit-bid print: join 1 tick under mid
    bid = _floor_tick(np.minimum(ref_bid + tick, pbm), tick)
    if P["fill_rule"] == "through":
        filled = d.min_sell_px.to_numpy(float) < bid - 1e-9
    else:
        filled = d.min_sell_px.to_numpy(float) <= bid + 1e-9
    ultra_ok = (bid >= 0.05) | (p_model / np.maximum(bid, 1e-9) >= P["ultra_ratio"])
    post = elig & (bid >= 0.02) & (bid <= P["p_hi"]) & ultra_ok & np.isfinite(bid)
    if np.isfinite(ask_est).any():
        post &= ~(np.isfinite(ask_est) & (bid >= ask_est))  # never cross the ask with a resting bid
    pas_fill = post & filled
    # ---- taker
    f_ask = fee_per_share(ask_est, rate, fexp)
    gate = elig & np.isfinite(ask_est) & (ask_est >= 0.02) & (ask_est <= P["p_hi"]) & \
        ((p_sh - ask_est - f_ask - P["delta_as"]) >= P["delta_take"]) & \
        (core.ev_net(p_sh, np.where(np.isfinite(ask_est), ask_est, 1.0), f_ask) >= P["tau_take"])
    nb = d.next_buy_px.to_numpy(float)
    f_nb = fee_per_share(nb, rate, fexp)
    exec_ok = np.isfinite(nb) & ((p_sh - nb - f_nb - P["delta_as"]) >= P["delta_take"]) & \
        (core.ev_net(p_sh, np.where(np.isfinite(nb), nb, 1.0), f_nb) >= P["tau_take"]) & \
        ((nb >= 0.05) | (p_model / np.maximum(nb, 1e-9) >= P["ultra_ratio"])) & (nb >= 0.02)
    tak_fill = gate & exec_ok
    mode = P["exec_mode"]
    if mode == "passive":
        entry, is_taker = pas_fill, np.zeros(len(d), bool)
    elif mode == "taker":
        entry, is_taker = tak_fill, np.ones(len(d), bool)
    else:
        entry, is_taker = tak_fill | pas_fill, tak_fill
    price = np.where(is_taker, nb, bid)
    fee = np.where(is_taker, f_nb, 0.0)
    return P, d, dict(p_sh=p_sh, p_model=p_model, bid=bid, post=post, pas_fill=pas_fill, gate=gate, tak_fill=tak_fill,
                      entry=entry, is_taker=is_taker, price=price, fee=fee, rate=rate, fexp=fexp, elig=elig)


def _exits(P, d, A, idx):
    """For entry row indices idx: (exit_row or -1). Exit rules are evaluated on later grid rows of the
    same (market, side) using the observable bid estimate; exit crosses to that bid (taker sell)."""
    rule = P["exit"]
    n = len(d)
    grp = d.grp.to_numpy()
    out = np.full(len(idx), -1, dtype=np.int64)
    if rule == "hold" or len(idx) == 0:
        return out
    bid = d.bid_est.to_numpy(float)
    live = np.isfinite(bid)
    if rule in ("cashout96", "fv_overshoot"):
        trig = live & (bid >= core.RECYCLE_PX)
        if rule == "fv_overshoot":
            eps = np.maximum(P["eps_exit"], 0.15 * A["p_sh"])
            trig |= live & np.isfinite(A["p_sh"]) & (bid >= A["p_sh"] + eps)
        pos = np.where(trig, np.arange(n), n + 1)
        nxt = np.minimum.accumulate(pos[::-1])[::-1]  # next trigger row at or after i (any group)
        cand = np.where(idx + 1 < n, nxt[np.minimum(idx + 1, n - 1)], n + 1)
        ok = (cand < n) & (grp[np.minimum(cand, n - 1)] == grp[idx])
        out[ok] = cand[ok]
        return out
    if rule == "2x":
        starts = np.searchsorted(grp, grp[idx], side="right")  # end of group
        for k, i in enumerate(idx):
            seg = bid[i + 1:starts[k]]
            hit = np.nonzero(np.isfinite(seg) & (seg >= 2.0 * A["price"][i]))[0]
            if len(hit):
                out[k] = i + 1 + hit[0]
        return out
    raise ValueError(rule)


def simulate(params: dict | None = None) -> pd.DataFrame:
    P, d, A = prepare(params)
    cand = np.nonzero(A["entry"])[0]
    cols = ["sleeve", "market_id", "side", "event", "gamma_event", "tcluster", "week", "quarter", "asset", "payoff",
            "direction", "strike", "ts_entry", "end_ts", "ts_exit", "price", "p_model", "p_mkt", "p_shrunk", "q_fair",
            "fee_rate", "mode", "won", "shares", "cost", "f", "pnl", "exit_px", "exit_mode", "horizon_d", "band", "be", "condition_id"]
    if len(cand) == 0:
        return pd.DataFrame(columns=cols)
    grp = d.grp.to_numpy()
    first = np.concatenate([[True], grp[cand][1:] != grp[cand][:-1]])  # earliest fill per (market, side)
    idx = cand[first]
    ex_row = _exits(P, d, A, idx)
    t = d.t.to_numpy()
    end = d.end_ts.to_numpy()
    y = d.y.to_numpy(float)
    bid_est = d.bid_est.to_numpy(float)
    price, fee = A["price"][idx], A["fee"][idx]
    has_exit = ex_row >= 0
    exr = np.where(has_exit, ex_row, 0)
    exit_px = np.where(has_exit, bid_est[exr], np.nan)
    exit_fee = np.where(has_exit, fee_per_share(np.where(has_exit, exit_px, 0.5), A["rate"][idx], A["fexp"][idx]), 0.0)
    payoff_ps = np.where(has_exit, exit_px - exit_fee, y[idx])  # per share proceeds
    ts_exit = np.where(has_exit, t[exr], end[idx])
    unit_cost = price + fee
    # capacity (shares): fraction of the forward tape volume that would have traded with us
    cap_sh = P["cap_frac"] * np.where(A["is_taker"][idx], d.buy_sz.to_numpy(float)[idx], d.sell_sz.to_numpy(float)[idx])
    p_sh = A["p_sh"][idx]
    kelly = core.kelly_single(p_sh, price, fee, P["lam"])
    week = d.week.to_numpy()[idx]
    gev = d.event_id.to_numpy()[idx]
    order = np.argsort(t[idx], kind="stable")
    B0 = float(P["bankroll"])
    caps = P["caps"]
    equity, open_cost = B0, 0.0
    heap: list = []
    wk_used: dict = {}
    ev_used: dict = {}
    cost = np.zeros(len(idx))
    fr = np.zeros(len(idx))
    flat = P["sizing"] == "flat"
    for k in order:
        now = t[idx[k]]
        while heap and heap[0][0] <= now:
            _, c, pl = heapq.heappop(heap)
            equity += pl
            open_cost -= c
        if flat:
            want = P["flat_usd"]
        else:
            if equity <= 0:
                break
            f = kelly[k]
            if caps.get("pos") is not None:
                f = min(f, caps["pos"] * (0.5 if price[k] < 0.05 else 1.0))
            if caps.get("event") is not None:
                f = min(f, max(0.0, caps["event"] - ev_used.get(gev[k], 0.0)))
            if caps.get("week") is not None:
                f = min(f, max(0.0, caps["week"] - wk_used.get(week[k], 0.0)))
            if caps.get("portfolio") is not None:
                f = min(f, max(0.0, caps["portfolio"] - open_cost / equity))
            want = f * equity
        c = min(want, cap_sh[k] * unit_cost[k])
        if c < 1.0:
            continue
        sh = c / unit_cost[k]
        pl = sh * payoff_ps[k] - c
        cost[k] = c
        fr[k] = c / (equity if not flat else B0)
        ev_used[gev[k]] = ev_used.get(gev[k], 0.0) + fr[k]
        wk_used[week[k]] = wk_used.get(week[k], 0.0) + fr[k]
        open_cost += c
        heapq.heappush(heap, (ts_exit[k], c, pl))
    keep = cost > 0
    shares = np.where(keep, cost / unit_cost, 0.0)
    pnl = shares * payoff_ps - cost
    pm = d.p_mkt.to_numpy(float)[idx]
    band = pd.cut(price, [0, 0.02, 0.05, 0.10, 0.15, 0.25, 1.0], right=False,
                  labels=["<2c", "2-5c", "5-10c", "10-15c", "15-25c", ">=25c"]).astype(str)
    out = pd.DataFrame(dict(
        sleeve="B_crypto_barrier", market_id=d.market_id.to_numpy()[idx], side=d.side.to_numpy()[idx],
        event=d.event.to_numpy()[idx], gamma_event=gev, tcluster=week, week=week, quarter=d.quarter.to_numpy()[idx],
        asset=d.asset.to_numpy()[idx], payoff=d.payoff.to_numpy()[idx], direction=d.pos_dir.to_numpy()[idx],
        strike=d.strike.to_numpy()[idx], ts_entry=t[idx], end_ts=end[idx], ts_exit=ts_exit, price=price,
        p_model=A["p_model"][idx], p_mkt=pm, p_shrunk=p_sh, q_fair=p_sh, fee_rate=A["rate"][idx],
        mode=np.where(A["is_taker"][idx], "taker", "passive"), won=y[idx], shares=shares, cost=cost, f=fr, pnl=pnl,
        exit_px=exit_px, exit_mode=[core.exit_mode(None if not h else float(x)) for h, x in zip(has_exit, exit_px)],
        horizon_d=d.horizon_d.to_numpy()[idx], band=band, be=unit_cost, condition_id=d.condition_id.to_numpy()[idx]))
    return out[keep].sort_values("ts_entry", kind="stable").reset_index(drop=True)[cols]


def equity_curve(bets: pd.DataFrame, bankroll: float) -> pd.DataFrame:
    """Realised-equity path (PnL booked at exit/settlement) and drawdown statistics."""
    if len(bets) == 0:
        return pd.DataFrame(columns=["ts", "equity", "dd"])
    e = bets.sort_values("ts_exit")[["ts_exit", "pnl"]].groupby("ts_exit").pnl.sum().cumsum() + bankroll
    df = pd.DataFrame({"ts": e.index.to_numpy(), "equity": e.to_numpy()})
    peak = np.maximum.accumulate(np.concatenate([[bankroll], df.equity.to_numpy()]))[1:]
    df["dd"] = df.equity / peak - 1.0
    return df
