"""E1 simulator (Sleeve A weather ladders) — `simulate(params) -> DataFrame` (one row per simulated position).

Simulation only: replays the public trade tape; nothing here can place an order.

Execution model (tape-based; there is no historical order book):
  passive : resting YES bid b = floor_tick(min(p_bid_max, bid_proxy + tick, ask_proxy - tick)), alive from the
            decision time until the next grid decision time (last slot: until 1h before the local-day end).
            It is filled only by later TAKER flow that reached the YES-bid side at or through b
            (taker SELL YES at <= b, or taker BUY NO at >= 1-b; one row per taker action, so no tx is double
            counted). Volume printed strictly below b counts in full (price priority), volume printed exactly
            at b gets a 50% queue haircut, and we take at most `participation` (20%) of that eligible volume.
  taker   : GATED on the causal ask proxy c.ask (last YES-ask-side print with ts <= t0) — never on future prints.
            If gated in, a marketable limit at c.ask + take_slip is sent; it fills at the next YES-ask-side taker
            print within 2h (VWAP of prints within 2c of it) only if that VWAP is at/below the limit, at most 20%
            of that printed volume, plus fee r*p*(1-p) per share. Unfilled taker orders are kept as rows.
Sizing    : joint mutually-exclusive Kelly over the (max 3) selected bins of the ladder, x lambda, then
            Tier-1/2/3 caps and a 35% total-open cap, processed in time order.
"""
from __future__ import annotations

import heapq
import os

import numpy as np
import pandas as pd

from .. import core

ROOT = "/srv/longshot-data/e1"
NEXT_GAP_H = {42: 12, 30: 12, 18: 3, 15: 3, 12: 3, 9: 3, 6: 3}   # order life (h) = time to next re-quote
DEFAULTS = dict(
    w=0.325, pool="logodds", tau_maker=0.20, delta_as=0.01, delta_take=0.06, tau_take=0.45,
    exec_mode="hybrid", lam=0.175, exit="hold", eps_exit=None, bankroll=2500.0,
    caps=dict(pos=0.01, event=0.02, cluster=0.04, open=0.35),
    band=(0.06, 0.24), max_bins=3, min_vol=10000.0, min_ladder_usd=5000.0, leads=(42, 30, 18, 15, 12, 9, 6),
    participation=0.20, queue_haircut=0.5, take_slip=0.02, intraday=True, truth_ok_only=True, p_col=None,
)
_CACHE: dict = {}


def kelly_joint_fast(p_hat, prices, lam=1.0):
    """Exact solution of core.kelly_joint's program (mutually exclusive outcomes + residual 'none wins' state).

    Sort by p/price; include bins while p_k/price_k > R, R = (1 - sum_S p)/(1 - sum_S price); f_k = p_k - R*price_k.
    (Smoczynski & Tomkins 2010.) Unit-tested against the iterative core.kelly_joint.
    """
    p_hat = np.asarray(p_hat, float)
    prices = np.asarray(prices, float)
    f = np.zeros(len(p_hat))
    order = [k for k in np.argsort(-(p_hat / prices)) if p_hat[k] > prices[k]]  # spec: only bins with p_hat > price
    sp = spr = 0.0
    R = 1.0
    S = []
    for k in order:
        if p_hat[k] / prices[k] > R and spr + prices[k] < 1:
            S.append(k)
            sp += p_hat[k]
            spr += prices[k]
            R = (1 - sp) / (1 - spr)
        else:
            break
    for k in S:
        f[k] = max(0.0, p_hat[k] - R * prices[k])
    return lam * f


def load(root: str = ROOT) -> dict:
    if root in _CACHE:
        return _CACHE[root]
    c = pd.read_parquet(os.path.join(root, "candidates.parquet"))
    c = c.sort_values(["ts", "event_id", "lead_h", "bin_order"], kind="stable").reset_index(drop=True)
    z = np.load(os.path.join(root, "tape.npz"))
    ts, px, sz, sell, off = z["ts"], z["px"].astype("float64"), z["sz"].astype("float64"), z["sell"], z["off"]
    n = len(c)
    t0 = c.ts.to_numpy()
    t1 = np.minimum(t0 + c.lead_h.map(NEXT_GAP_H).to_numpy() * 3600, c.end_ts.to_numpy() - 3600)
    bi = c.bin_idx.to_numpy()
    w_px, w_cum, w_off = [], [], [0]
    a1 = np.full(n, np.nan); a_vwap = np.full(n, np.nan); a_avail = np.zeros(n); a_t = np.zeros(n, "int64")
    for i in range(n):
        o0, o1 = off[bi[i]], off[bi[i] + 1]
        tt = ts[o0:o1]
        i0, i1 = np.searchsorted(tt, t0[i], "right"), np.searchsorted(tt, t1[i], "right")
        s = sell[o0 + i0:o0 + i1]
        p, q = px[o0 + i0:o0 + i1][s], sz[o0 + i0:o0 + i1][s]
        o = np.argsort(p, kind="stable")
        w_px.append(p[o]); w_cum.append(np.cumsum(q[o])); w_off.append(w_off[-1] + len(p))
        i2 = np.searchsorted(tt, t0[i] + 7200, "right")
        b = ~sell[o0 + i0:o0 + i2]
        if b.any():
            pb, qb = px[o0 + i0:o0 + i2][b], sz[o0 + i0:o0 + i2][b]
            a1[i] = pb[0]; a_t[i] = tt[i0:i2][b][0]
            m = pb <= pb[0] + 0.02
            a_avail[i] = qb[m].sum(); a_vwap[i] = max(pb[0], float((pb[m] * qb[m]).sum() / qb[m].sum()))
    key = (c.event_id.astype(str) + "|" + c.lead_h.astype(str)).to_numpy()
    gstart = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    gend = np.r_[gstart[1:], n]
    lut = {(e, b, L): i for i, (e, b, L) in enumerate(zip(c.event_id, c.bin_idx, c.lead_h))}
    d = dict(c=c, ts=ts, px=px, sz=sz, sell=sell, off=off, t1=t1, w_px=np.concatenate(w_px) if w_px else np.array([]),
             w_cum=np.concatenate(w_cum) if w_cum else np.array([]), w_off=np.array(w_off), a1=a1, a_vwap=a_vwap,
             a_avail=a_avail, a_t=a_t, gstart=gstart, gend=gend, lut=lut)
    _CACHE[root] = d
    return d


def _through_volume(d, i, b, haircut):
    o0, o1 = d["w_off"][i], d["w_off"][i + 1]
    if o1 <= o0:
        return 0.0
    p, cum = d["w_px"][o0:o1], d["w_cum"][o0:o1]
    j_lt = np.searchsorted(p, b - 5e-4, "right")       # strictly below b
    j_le = np.searchsorted(p, b + 5e-4, "right")       # at or below b
    v_lt = cum[j_lt - 1] if j_lt > 0 else 0.0
    v_le = cum[j_le - 1] if j_le > 0 else 0.0
    return v_lt + haircut * (v_le - v_lt)


def _exit(d, ps, P, i, t_fill, price, policy, eps_exit, fee_rate):
    """Return (exit_px or None). Exits sell into bid-side evidence (a taker hit a YES bid at that price)."""
    if policy == "hold":
        return None
    c = d["c"]
    bi = int(c.bin_idx.iat[i])
    o0, o1 = d["off"][bi], d["off"][bi + 1]
    tt, pp, ss = d["ts"][o0:o1], d["px"][o0:o1], d["sell"][o0:o1]
    j = np.searchsorted(tt, t_fill, "right")
    tt, pp = tt[j:][ss[j:]], pp[j:][ss[j:]]
    if not len(tt):
        return None
    best_t, best_px = None, None

    def first(mask):
        k = np.flatnonzero(mask)
        return (tt[k[0]], pp[k[0]]) if len(k) else None

    hit = first(pp >= core.RECYCLE_PX) if policy in ("cashout96", "fv_overshoot") else None
    if hit:
        best_t, best_px = hit
    if policy == "2x":
        hit = first(pp >= 2 * price)
        if hit:
            best_t, best_px = hit
    if policy == "fv_overshoot":
        ev_id, end_ts = c.event_id.iat[i], int(c.end_ts.iat[i])
        for L in P["leads_sorted"]:
            tL = end_ts - L * 3600
            hi_t = end_ts if L == P["leads_sorted"][-1] else tL + NEXT_GAP_H[L] * 3600
            if hi_t <= t_fill:
                continue
            k = d["lut"].get((ev_id, bi, L))
            if k is None or not np.isfinite(ps[k]):
                continue
            eps = eps_exit if eps_exit is not None else float(core.overshoot_eps(ps[k]))
            thr = ps[k] + eps
            lo_t = max(tL, t_fill)
            hit = first((tt > lo_t) & (tt <= hi_t) & (pp >= thr))
            if hit and (best_t is None or hit[0] < best_t):
                best_t, best_px = hit
                break
    return None if best_t is None else float(best_px)


def simulate(params: dict | None = None, root: str = ROOT) -> pd.DataFrame:
    P = {**DEFAULTS, **(params or {})}
    P["caps"] = {**DEFAULTS["caps"], **(P.get("caps") or {})}
    P["leads_sorted"] = sorted(P["leads"], reverse=True)
    d = load(root)
    c = d["c"]
    B = float(P["bankroll"])
    pm = c[P["p_col"]].to_numpy() if P["p_col"] else (c.p_model if P["intraday"] else c.p_emos).to_numpy()
    mk = c.p_mkt.to_numpy()
    ps = np.where(np.isfinite(mk) & (mk > 0) & (mk < 1), core.shrink(pm, np.clip(mk, 1e-4, 1 - 1e-4), P["w"], P["pool"]), np.nan)
    fee_rate, tick = c.fee_rate.to_numpy(), c.tick.to_numpy()
    lo_b, hi_b = P["band"]
    elig = (np.isfinite(ps) & (c.n_train.to_numpy() > 0) & (c.vol_before.to_numpy() >= P["min_vol"])
            & (c.ladder_usd_before.to_numpy() >= P["min_ladder_usd"]) & c.lead_h.isin(P["leads"]).to_numpy())
    if P["truth_ok_only"]:
        elig &= c.truth_ok.to_numpy()
    # passive quote
    bmax = core.p_bid_max(ps, P["delta_as"], P["tau_maker"])
    bid, ask = c.bid.to_numpy(), c.ask.to_numpy()
    b = np.fmin(bmax, np.where(np.isfinite(bid), bid + tick, bmax))
    b = np.fmin(b, np.where(np.isfinite(ask), ask - tick, b))
    b = np.floor(b / tick + 1e-9) * tick
    pas_ok = elig & (b >= lo_b) & (b <= hi_b)
    # taker — CAUSAL GATE (anti-regression rule 3). Every decision quantity (gate, band, ranking, Kelly size)
    # reads `a_gate` = c.ask, the YES-ask proxy built from prints with ts <= t0. Execution reads `a_fill`
    # (prints strictly after t0) and only through a marketable limit placed at t0: a_gate + take_slip.
    a_gate = ask
    a_fill = d["a_vwap"]
    fee_g = core.taker_fee(a_gate, fee_rate)
    with np.errstate(all="ignore"):
        if P["exec_mode"] == "taker":
            tak_ok = elig & np.isfinite(a_gate) & (core.ev_net(ps, a_gate, fee_g) >= P["tau_maker"]) & (ps - a_gate - fee_g - P["delta_as"] > 0)
        else:
            tak_ok = elig & np.isfinite(a_gate) & core.taker_ok(ps, a_gate, fee_rate, P["delta_as"], P["delta_take"], P["tau_take"])
        tak_ok &= (a_gate >= lo_b) & (a_gate <= hi_b)
        tak_fillable = np.isfinite(a_fill) & (a_fill <= a_gate + P["take_slip"] + 1e-9)
    fee_f = core.taker_fee(a_fill, fee_rate)
    if P["exec_mode"] == "passive":
        tak_ok[:] = False
    if P["exec_mode"] == "taker":
        pas_ok[:] = False
    any_ok = pas_ok | tak_ok
    rows = []
    ev_used, cl_used = {}, {}
    open_heap, open_tot = [], 0.0
    ev_ids, tcl, end_ts, tsd = c.event_id.to_numpy(), c.tcluster.to_numpy(), c.end_ts.to_numpy(), c.ts.to_numpy()
    cs = np.r_[0, np.cumsum(any_ok)]
    caps = P["caps"]
    for g0, g1 in zip(d["gstart"], d["gend"]):
        if cs[g1] == cs[g0]:
            continue
        idx = np.arange(g0, g1)[any_ok[g0:g1]]
        use_t = tak_ok[idx]
        px_e = np.where(use_t, a_gate[idx], b[idx])      # decision price (known at t0)
        fee_e = np.where(use_t, fee_g[idx], 0.0)
        ev_e = (ps[idx] - px_e - fee_e) / px_e
        keep = np.argsort(-ev_e)[:P["max_bins"]]
        keep = keep[ev_e[keep] > 0]
        if not len(keep):
            continue
        idx, use_t, px_e, fee_e = idx[keep], use_t[keep], px_e[keep], fee_e[keep]
        f = kelly_joint_fast(ps[idx], px_e + fee_e, P["lam"])
        now = tsd[g0]
        while open_heap and open_heap[0][0] <= now:
            open_tot -= heapq.heappop(open_heap)[1]
        e_id, cl = ev_ids[g0], tcl[g0]
        for j, i in enumerate(idx):
            fj = min(f[j], caps["pos"])
            fj = min(fj, caps["event"] - ev_used.get(e_id, 0.0), caps["cluster"] - cl_used.get(cl, 0.0),
                     caps["open"] - open_tot / B)
            if fj <= 0:
                continue
            want_sh = fj * B / (px_e[j] + fee_e[j])
            if use_t[j]:
                if not tak_fillable[i]:   # tape never traded at/below our limit within 2h: order sent, unfilled
                    rows.append((i, "taker", px_e[j], 0.0, 0.0, fj, False, np.nan, 0.0, want_sh))
                    continue
                sh = min(want_sh, P["participation"] * d["a_avail"][i])
                t_fill = int(d["a_t"][i])
                px_x, fee_x = float(a_fill[i]), float(fee_f[i])   # execution price: prints > t0
            else:
                sh = min(want_sh, P["participation"] * _through_volume(d, i, b[i], P["queue_haircut"]))
                t_fill = None
                px_x, fee_x = float(px_e[j]), 0.0
            cost = sh * (px_x + fee_x)
            if cost < 1.0:
                rows.append((i, "taker" if use_t[j] else "passive", px_e[j], 0.0, 0.0, fj, False, np.nan, 0.0, want_sh))
                continue
            if t_fill is None:  # first bid-side taker print at/through our bid inside the order window
                bi = int(c.bin_idx.iat[i]); o0, o1 = d["off"][bi], d["off"][bi + 1]
                tt = d["ts"][o0:o1]
                m = (tt > tsd[i]) & (tt <= d["t1"][i]) & d["sell"][o0:o1] & (d["px"][o0:o1] <= b[i] + 5e-4)
                t_fill = int(tt[m][0])
            ev_used[e_id] = ev_used.get(e_id, 0.0) + cost / B
            cl_used[cl] = cl_used.get(cl, 0.0) + cost / B
            open_tot += cost
            heapq.heappush(open_heap, (int(end_ts[i]), cost))
            ex_px = _exit(d, ps, P, i, t_fill, px_x, P["exit"], P["eps_exit"], fee_rate[i])
            rows.append((i, "taker" if use_t[j] else "passive", px_x, sh, cost, cost / B, True,
                         np.nan if ex_px is None else ex_px, t_fill, want_sh))
    r = pd.DataFrame(rows, columns=["i", "mode", "price", "shares", "cost", "f", "filled", "exit_px", "ts_fill", "want_shares"])
    if not len(r):
        return r
    k = r.i.to_numpy()
    out = c.iloc[k][["event", "event_id", "tcluster", "week", "city", "region", "date", "fam", "lead_h", "bin_order",
                     "bin_idx", "end_ts", "p_model", "p_mkt", "fee_rate", "truth_ok", "vol_before"]].reset_index(drop=True)
    out.insert(0, "sleeve", "A_weather")
    out["ts_entry"] = c.ts.to_numpy()[k]
    out["p_shrunk"] = ps[k]
    out["q_fair"] = ps[k]
    out["won"] = c.y.to_numpy()[k]
    for col in ("mode", "price", "shares", "cost", "f", "filled", "exit_px", "ts_fill", "want_shares"):
        out[col] = r[col].to_numpy()
    y = out.won.to_numpy(float)
    ex = out.exit_px.to_numpy()
    sell_fee = np.where(np.isfinite(ex), out.fee_rate * ex * (1 - ex) * out.shares, 0.0)
    out["pnl"] = np.where(np.isfinite(ex), out.shares * ex - sell_fee, out.shares * y) - out.cost
    out["be"] = np.where(out.shares > 0, out.cost / out.shares.where(out.shares > 0, 1.0), out.price)  # entry px + fee/share
    out["clv_key"] = out.bin_idx
    out["exit_mode"] = [core.exit_mode(None if not np.isfinite(x) else float(x)) for x in ex]
    out["bankroll"] = B
    return out


def filled(df: pd.DataFrame) -> pd.DataFrame:
    return df[df.filled].reset_index(drop=True)
