"""E1 build steps (run on the server; reads/writes /srv/longshot-data/e1):

  python -m longshot.weather.build train   # station-day features, walk-forward EMOS, truth validation
  python -m longshot.weather.build cands   # market state from trade tape -> candidates.parquet + tape.npz
"""
from __future__ import annotations

import argparse
import glob
import os

import numpy as np
import pandas as pd

from . import model as M
from .ladders import STATIONS

ROOT = "/srv/longshot-data/e1"
RES = "/srv/longshot/experiments/E1_weather_replay/results"
E0 = pd.Timestamp("1970-01-01", tz="UTC")


def station_days(icao: str, start="2025-05-02", end="2026-12-02") -> pd.DataFrame:
    tz = STATIONS[icao][0]
    d = pd.date_range(start, end, freq="D")
    ds = d.tz_localize(tz).tz_convert("UTC")
    de = (d + pd.Timedelta(days=1)).tz_localize(tz).tz_convert("UTC")
    return pd.DataFrame(dict(icao=icao, date=d.strftime("%Y-%m-%d"), dnum=(d - pd.Timestamp("1970-01-01")).days,
                             day_start=(ds - E0) // pd.Timedelta(seconds=1), day_end=(de - E0) // pd.Timedelta(seconds=1)))


def to_epoch(s: pd.Series) -> np.ndarray:
    return (s.dt.tz_convert("UTC").dt.tz_localize(None) - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)


def step_train(root: str):
    st = pd.read_parquet(os.path.join(root, "stations.parquet"))
    rows, daily = [], []
    for icao in st.icao:
        if not (os.path.exists(os.path.join(root, "forecast", icao + ".parquet"))
                and os.path.exists(os.path.join(root, "metar", icao + ".parquet"))):
            print("missing data", icao)
            continue
        sd = M.StationData(root, icao)
        for r in station_days(icao).itertuples():
            ro = M.routine_only(icao, r.date)
            daily.append(dict(icao=icao, date=r.date, y_all=sd.obs_max(r.day_start, r.day_end, False),
                              y_routine=sd.obs_max(r.day_start, r.day_end, True),
                              y_body_all=sd.obs_max(r.day_start, r.day_end, False, body_only=True),
                              n_obs=sd.n_obs(r.day_start, r.day_end)))
            for L in M.LEADS_H:
                f = M.features(sd, r.day_start, r.day_end, L, ro)
                rows.append(dict(icao=icao, date=r.date, dnum=r.dnum, lead_h=L, **f))
        print("features", icao, flush=True)
    tr = pd.DataFrame(rows)
    # a station-day with sparse reports is not a valid training target
    dd = pd.DataFrame(daily)
    tr = tr.merge(dd[["icao", "date", "n_obs"]], on=["icao", "date"])
    tr.loc[tr.n_obs < 18, "y_fut"] = np.nan
    fit = M.walk_forward_fit(tr)
    fit.to_parquet(os.path.join(root, "emos.parquet"))
    dd.to_parquet(os.path.join(root, "daily_obs.parquet"))
    # ---- truth reconstruction vs Polymarket's resolved bin ----
    ev = pd.read_parquet(os.path.join(root, "events.parquet"))
    bins = pd.read_parquet(os.path.join(root, "bins.parquet"), columns=["event_id", "lo", "hi", "y"])
    win = bins[bins.y == 1].set_index("event_id")
    e = ev.merge(dd, on=["icao", "date"], how="left").join(win[["lo", "hi"]], on="event_id")
    for v in ("all", "routine", "body_all"):
        val = np.array([M.resolved_value(y, u) for y, u in zip(e[f"y_{v}"], e.unit)])
        e[f"ok_{v}"] = (val >= e.lo) & (val <= e.hi)
        e[f"v_{v}"] = val
    e["has_obs"] = e.n_obs.fillna(0) >= 18
    os.makedirs(RES, exist_ok=True)
    g = e.groupby(["fam", "unit"]).agg(n=("event_id", "size"), has_obs=("has_obs", "mean"), agree_all=("ok_all", "mean"),
                                       agree_routine=("ok_routine", "mean"), agree_body_all=("ok_body_all", "mean")).reset_index()
    g.to_csv(os.path.join(RES, "truth_agreement_by_rule.csv"), index=False)
    print(g.round(3).to_string())
    # Report set applied: US (K***) stations under the 2026-10-23 METAR rule -> routine reports only (IEM
    # report_type=3); everything else -> all archived reports. (IEM's routine/special tagging of non-US
    # half-hourly METARs is unreliable: "routine only" agrees 93.9% there vs 99.9% for all reports.)
    e["ok_rule"] = np.where((e.fam == "metar") & (e.unit == "F"), e.ok_routine, e.ok_all)
    c = e.groupby(["city", "icao", "fam"]).agg(n=("event_id", "size"), has_obs=("has_obs", "mean"),
                                               agree=("ok_rule", "mean")).reset_index()
    c.to_csv(os.path.join(RES, "truth_agreement_by_city.csv"), index=False)
    print(c.sort_values("agree").head(25).round(3).to_string())
    # station-level reliability flag (city x station x rule family agreement >= 90% with resolved bins):
    # used to exclude unreliable settlement mappings symmetrically (all bins, winners and losers alike).
    c["station_ok"] = (c.agree >= 0.90) & (c.has_obs >= 0.95)
    e = e.merge(c[["city", "icao", "fam", "station_ok"]], on=["city", "icao", "fam"], how="left")
    e["ok_rule"] = e.station_ok.fillna(False)
    e[["event_id", "ok_rule", "has_obs", "v_all", "v_routine"]].to_parquet(os.path.join(root, "truth_check.parquet"))
    print("events in unreliable station groups:", int((~e.ok_rule).sum()), "of", len(e))
    # EMOS point accuracy by lead (walk-forward, all station-days)
    f2 = fit[np.isfinite(fit.mu) & np.isfinite(fit.y_fut)]
    acc = f2.assign(err=f2.mu - f2.y_fut, raw=f2.f_rem - f2.y_fut).groupby("lead_h").agg(
        n=("err", "size"), emos_mae=("err", lambda x: x.abs().mean()), emos_bias=("err", "mean"),
        raw_mae=("raw", lambda x: x.abs().mean()), raw_bias=("raw", "mean"), sd_pred=("sd", "mean")).reset_index()
    acc.to_csv(os.path.join(RES, "emos_accuracy_by_lead.csv"), index=False)
    print(acc.round(3).to_string())


def yes_eq_prints(t: pd.DataFrame, tok_yes: str, tok_no: str):
    """Taker prints on a bin as YES-equivalent (time, price_yes, size, sell_eq).

    sell_eq=True  : taker SELL YES or taker BUY NO  -> liquidity taken from the YES-bid side (could hit a resting YES bid)
    sell_eq=False : taker BUY YES or taker SELL NO  -> liquidity taken from the YES-ask side
    One row per taker action; maker rows of the same transaction are not used, so nothing is double counted.
    """
    a = t[(t.token_id == tok_yes) & t.is_taker]
    b = t[(t.token_id == tok_no) & t.is_taker]
    ts = np.concatenate([a.timestamp.to_numpy(), b.timestamp.to_numpy()])
    px = np.concatenate([a.price.to_numpy("float64"), 1.0 - b.price.to_numpy("float64")])
    sz = np.concatenate([a["size"].to_numpy("float64"), b["size"].to_numpy("float64")])
    sell = np.concatenate([~a.is_buy.to_numpy(bool), b.is_buy.to_numpy(bool)])
    via_no = np.concatenate([np.zeros(len(a), bool), np.ones(len(b), bool)])
    o = np.argsort(ts, kind="stable")
    return ts[o], px[o], sz[o], sell[o], via_no[o]


def market_state(ts, px, sell, t, look_ba=6 * 3600, look_last=12 * 3600):
    """Bid/ask/mid proxies from the tape at time t (prints with ts <= t only)."""
    j = np.searchsorted(ts, t, "right")
    bid = ask = last = np.nan
    if j > 0:
        i0 = np.searchsorted(ts, t - look_ba, "left")
        s = sell[i0:j]
        p = px[i0:j]
        if s.any():
            bid = p[s][-1]
        if (~s).any():
            ask = p[~s][-1]
        if ts[j - 1] >= t - look_last:
            last = px[j - 1]
    if np.isfinite(bid) and np.isfinite(ask) and ask >= bid:
        mid = (bid + ask) / 2
    else:
        mid = last
    return bid, ask, last, mid


def step_cands(root: str, max_events: int = 0):
    ev = pd.read_parquet(os.path.join(root, "events.parquet"))
    bins = pd.read_parquet(os.path.join(root, "bins.parquet"))
    em = pd.read_parquet(os.path.join(root, "emos.parquet")).set_index(["icao", "date", "lead_h"])
    tc = pd.read_parquet(os.path.join(root, "truth_check.parquet")).set_index("event_id")
    have = {os.path.basename(p)[:-8] for p in glob.glob(os.path.join(root, "trades", "*.parquet"))}
    if max_events:  # pre-declared outcome-blind subset: first N events in md5(event_id) order (the pull order)
        from .pull_trades import order_key
        first = sorted(ev.event_id.astype(str), key=order_key)[:max_events]
        print("subset: first", max_events, "events in md5 order; missing tapes:", len(set(first) - have))
        have &= set(first)
    ev = ev[ev.event_id.astype(str).isin(have)].sort_values("day_end")
    bgrp = {k: g.sort_values("lo") for k, g in bins.groupby("event_id")}
    cands = []
    T_ts, T_px, T_sz, T_sell, off = [], [], [], [], [0]
    nbin = 0
    via_no_sell_sz = tot_sell_sz = 0.0
    for n_ev, e in enumerate(ev.itertuples()):
        t = pd.read_parquet(os.path.join(root, "trades", f"{e.event_id}.parquet"))
        b = bgrp[e.event_id]
        de, ds = int(e.day_end.timestamp()), int(e.day_start.timestamp())
        lo, hi = b.lo.to_numpy(), b.hi.to_numpy()
        tapes = []
        for r in b.itertuples():
            tp = yes_eq_prints(t, r.token_yes, r.token_no)
            tapes.append(tp)
            keep = tp[0] <= de + 36 * 3600
            T_ts.append(tp[0][keep].astype("int64")); T_px.append(tp[1][keep].astype("float32"))
            T_sz.append(tp[2][keep].astype("float32")); T_sell.append(tp[3][keep])
            off.append(off[-1] + int(keep.sum()))
            tot_sell_sz += float(tp[2][tp[3]].sum()); via_no_sell_sz += float(tp[2][tp[3] & tp[4]].sum())
        usd_all = [(tp[0], tp[1] * tp[2]) for tp in tapes]
        for L in M.LEADS_H:
            key = (e.icao, e.date, L)
            if key not in em.index:
                continue
            f = em.loc[key]
            if not np.isfinite(f.mu):
                continue
            tdec = de - L * 3600
            p_id = M.ladder_probs(f.mu, f.sd, f.m_run, lo, hi, e.unit, intraday=True)
            p_em = M.ladder_probs(f.mu, f.sd, f.m_run, lo, hi, e.unit, intraday=False)
            lad_usd = sum(float(u[np.searchsorted(ts_, tdec, "right") - 1 >= np.arange(len(u))].sum()) if len(u) else 0.0
                          for ts_, u in usd_all)
            for k, r in enumerate(b.itertuples()):
                ts_, px_, sz_, sell_, _ = tapes[k]
                bid, ask, last, mid = market_state(ts_, px_, sell_, tdec)
                j = np.searchsorted(ts_, tdec, "right")
                cands.append((e.event_id, e.event, e.city, e.region, e.date, e.fam, e.unit, L, tdec, de, nbin + k,
                              r.market_id, int(r.bin_order), r.lo, r.hi, int(r.y), p_id[k], p_em[k], mid, bid, ask, last,
                              float(sz_[:j].sum()), lad_usd, float(r.fee_rate), float(r.tick), f.m_run, f.mu, f.sd,
                              int(f.n_train), bool(tc.ok_rule.get(e.event_id, False))))
        nbin += len(b)
        if n_ev % 500 == 0:
            print("cands", n_ev, len(ev), len(cands), flush=True)
    cols = ["event_id", "event", "city", "region", "date", "fam", "unit", "lead_h", "ts", "end_ts", "bin_idx",
            "market_id", "bin_order", "lo", "hi", "y", "p_model", "p_emos", "p_mkt", "bid", "ask", "last",
            "vol_before", "ladder_usd_before", "fee_rate", "tick", "m_run", "mu", "sd", "n_train", "truth_ok"]
    c = pd.DataFrame(cands, columns=cols)
    c["tcluster"] = c.date + "|" + c.region
    c["week"] = pd.to_datetime(c.date).dt.strftime("%G-W%V")
    c.to_parquet(os.path.join(root, "candidates.parquet"))
    np.savez(os.path.join(root, "tape.npz"), ts=np.concatenate(T_ts), px=np.concatenate(T_px),
             sz=np.concatenate(T_sz), sell=np.concatenate(T_sell), off=np.array(off, dtype="int64"))
    print("candidates", c.shape, "events", c.event.nunique())
    print(f"bid-side taker volume arriving via NO-token buys: {via_no_sell_sz / max(tot_sell_sz, 1):.3f}")
    with open(os.path.join(RES, "tape_notes.txt"), "w") as fh:
        fh.write(f"events_with_tape={c.event.nunique()}\nshare_of_bid_side_taker_volume_via_NO_buys={via_no_sell_sz / max(tot_sell_sz, 1):.4f}\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["train", "cands"])
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--max-events", type=int, default=0)
    a = ap.parse_args()
    step_train(a.root) if a.step == "train" else step_cands(a.root, a.max_events)
