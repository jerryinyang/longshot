"""E4 live-snapshot probes on recorder data (shadow only). Run on research-server:

  .venv/bin/python experiments/E4_conditional_probes/run_e4_live.py sports   [--start YYYY-MM-DD --end YYYY-MM-DD]
  .venv/bin/python experiments/E4_conditional_probes/run_e4_live.py deadline [--start ... --end ...]

sports   — E4a Polymarket side: how much executable resting depth exists on 15-25c moneyline long-shots
           (kill criterion: depth < $1k), spreads, and — once the `sharp_odds` stream exists — devigged
           Pinnacle/Betfair dislocations p_sharp - p_poly_bid >= 3pp with queue-aware shadow fills.
deadline — E4b live shadow: queue-aware resting bids 3-15c placed 6h-24h before the scheduled endDate on
           binaries whose cheap side fell > 25% in 24h; fills from the backfilled tape; 1h/6h/24h CLV.
"""
import argparse
import json
import os

import numpy as np
import pandas as pd

from longshot import poly, shadow, stats
from longshot.recorder import read
from longshot.recorder.universe import _ts

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(RES, exist_ok=True)


def longshot_view(s: pd.DataFrame) -> pd.DataFrame:
    """Re-express each YES-token book as the book of the market's long-shot side (the side priced < 50c).

    For the NO side: NO bid = 1 - YES ask, NO ask = 1 - YES bid, and depth swaps sides (shares are 1:1;
    USD depth is re-priced at the NO price).
    """
    s = s.dropna(subset=["mid"]).copy()
    yes = s.mid <= 0.5
    s["ls_side"] = np.where(yes, "YES", "NO")
    s["ls_bid"] = np.where(yes, s.bid, 1 - s.ask)
    s["ls_ask"] = np.where(yes, s.ask, 1 - s.bid)
    s["ls_mid"] = np.where(yes, s.mid, 1 - s.mid)
    # USD at the long-shot price: shares resting on the opposite YES side * long-shot price
    s["ls_ask_sz"] = np.where(yes, s.ask_sz, s.bid_sz)
    s["ls_bid_sz"] = np.where(yes, s.bid_sz, s.ask_sz)
    s["ls_ask_usd_top"] = s.ls_ask_sz * s.ls_ask
    s["ls_bid_usd_top"] = s.ls_bid_sz * s.ls_bid
    return s


def sports(a):
    meta = read.meta()
    meta = meta[meta.sleeve == "sports"].set_index("token_yes")
    s = read.snapshots("sports", start=a.start, end=a.end)
    if s.empty:
        print("no sports snapshots yet")
        return
    s = longshot_view(s).join(meta[["market_id", "event_id", "question", "game_start", "fee_rate", "tags", "volume"]], on="token")
    s["gs"] = s.game_start.map(_ts)
    s["h_to_start"] = (s.gs - s.t / 1000) / 3600
    pre = s[(s.h_to_start >= 4) & (s.h_to_start <= 7 * 24)]                  # spec window: 4h-7d pre-match
    band = pre[(pre.ls_ask >= 0.15) & (pre.ls_ask <= 0.25)]
    rows = []
    for name, d in (("all_prematch_recorded", pre), ("ask_in_15_25c", band)):
        if d.empty:
            continue
        per_mkt = d.groupby("market_id").agg(spread=("spread", "median"), ask_usd=("ls_ask_usd_top", "median"),
                                             bid_usd=("ls_bid_usd_top", "median"), snaps=("t", "nunique"))
        rows.append(dict(set=name, markets=len(per_mkt), events=d.event_id.nunique(), snapshots=d.t.nunique(),
                         spread_median=per_mkt.spread.median(), spread_p75=per_mkt.spread.quantile(.75),
                         best_ask_usd_median=per_mkt.ask_usd.median(), best_ask_usd_p75=per_mkt.ask_usd.quantile(.75),
                         best_bid_usd_median=per_mkt.bid_usd.median(), best_bid_usd_p75=per_mkt.bid_usd.quantile(.75),
                         share_mkts_best_bid_ge_1k=(per_mkt.bid_usd >= 1000).mean(),
                         share_mkts_best_ask_ge_1k=(per_mkt.ask_usd >= 1000).mean(),
                         fee_rate_median=d.fee_rate.median()))
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(RES, "e4a_polymarket_depth.csv"), index=False)
    print(t.T.round(3).to_string())
    n_sharp = sum(1 for _ in read.rows("sharp_odds", start=a.start, end=a.end))
    print(f"\nsharp_odds rows: {n_sharp}" + ("  -> dislocation analysis UNEXECUTED (no ODDS_API_KEY configured)" if not n_sharp else ""))


def deadline(a):
    meta = read.meta()
    meta = meta[meta.sleeve == "deadline"]
    s = read.snapshots("deadline", start=a.start, end=a.end)
    if s.empty or meta.empty:
        print("no deadline snapshots yet")
        return
    meta = meta.assign(T=meta.end_date.map(_ts)).set_index("token_yes")
    s = longshot_view(s).join(meta[["market_id", "condition_id", "event_id", "question", "T", "token_no", "volume"]], on="token")
    s["ts"] = s.t / 1000
    s["h_to_end"] = (s["T"] - s.ts) / 3600
    orders = []
    for tok, g in s.sort_values("t").groupby("token"):
        g = g.reset_index(drop=True)
        win = g[(g.h_to_end <= 24) & (g.h_to_end >= 6)]
        for r in win.itertuples():
            prev = g[(g.ts <= r.ts - 24 * 3600) & (g.ts >= r.ts - 36 * 3600)]
            if prev.empty:
                continue                                   # need our own 24h-old snapshot (no look-back proxy)
            p_prev = prev.iloc[-1].ls_mid if prev.iloc[-1].ls_side == r.ls_side else 1 - prev.iloc[-1].ls_mid
            if not (r.ls_mid <= 0.75 * p_prev):
                continue
            b = round(min(r.ls_bid + 0.01, r.ls_ask - 0.01), 3)   # improve the bid by a tick, never cross
            if not (0.03 <= b <= 0.15):
                continue
            yes = r.ls_side == "YES"
            orders.append(dict(order_id=len(orders), token=tok if yes else r.token_no, comp_token=r.token_no if yes else tok,
                               book_token=tok, ls_side=r.ls_side, condition_id=r.condition_id, event=r.event_id,
                               question=r.question, t_place=r.ts, t_cancel=r.T - 6 * 3600,
                               price=b, size=25.0 / b, p_mid=r.ls_mid, p_prev=p_prev, T=r.T))
            break                                          # one shadow order per market
    o = pd.DataFrame(orders)
    print(f"deadline markets recorded: {s.market_id.nunique()}, in 6-24h window: "
          f"{s[(s.h_to_end <= 24) & (s.h_to_end >= 6)].market_id.nunique()}, triggered shadow orders: {len(o)}")
    if o.empty:
        pd.DataFrame([dict(markets=s.market_id.nunique(), orders=0)]).to_csv(os.path.join(RES, "e4b_live_shadow.csv"), index=False)
        return
    trades = shadow.pull_taker_trades(sorted(o.condition_id.unique()), int(o.t_place.min()), int(o.t_cancel.max()))
    # recorded bid levels of the long-shot token: for NO-side orders the NO bid book is the mirrored YES ask book
    books = {}
    for r in read.rows("books_deadline", start=a.start, end=a.end):
        if r.get("k") == "snap":
            continue
        books.setdefault(("YES", r["a"]), []).append((r["t"], r.get("b") or []))
        books.setdefault(("NO", r["a"]), []).append((r["t"], [[round(1 - p, 4), q] for p, q in (r.get("s") or [])]))
    bk = {row.token: books.get((row.ls_side, row.book_token), []) for row in o.itertuples()}
    snaps = s.assign(mid=s.ls_mid)[["t", "token", "mid"]].merge(o[["book_token", "token"]].rename(
        columns={"book_token": "token", "token": "order_token"}), on="token").drop(columns="token").rename(columns={"order_token": "token"})
    ev = shadow.evaluate(o, bk, trades, snaps)
    ev.to_csv(os.path.join(RES, "e4b_live_shadow_orders.csv"), index=False)
    print(shadow.adverse_selection(ev).round(4).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["sports", "deadline"])
    ap.add_argument("--start")
    ap.add_argument("--end")
    a = ap.parse_args()
    {"sports": sports, "deadline": deadline}[a.what](a)
