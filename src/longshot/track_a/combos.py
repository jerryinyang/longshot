"""Stage 2.4a — native packaged combo / parlay markets ("X Combo", "... Parlay", tag parlay(s)) audit.

Run (server): python -m longshot.track_a.combos
Reads {DATA}/combo_events.json (Gamma) and {DATA}/combo_trades/*.parquet (Data API v2, both feeds, untruncated).
Writes {OUT}/stage2/combo_calibration.csv (realised ROI of BUY fills by price band and side, closed combos),
       combo_open_books.csv (spread / liquidity of open combos), combo_universe.csv.

Scope note: Polymarket's RFQ combo builder (`comboStatus=enabled` on single markets) has no public quote or fill
feed, so only the pre-packaged CLOB combo markets can be audited. The realised ROI of combo buyers by price band is
the empirical "vig" a combo buyer paid.
"""
from __future__ import annotations

import glob
import json

import numpy as np
import pandas as pd

from .. import poly
from .common import DATA, OUT, WEEK, twoway_boot
from ..recorder.universe import _ts

EDGES = [0, 0.05, 0.15, 0.30, 0.70, 0.85, 0.95, 0.995, 1.0001]
LABELS = ["<5c", "5-15c", "15-30c", "30-70c", "70-85c", "85-95c", "95-99.5c", ">99.5c"]
KEY = ["transaction_hash", "proxy_wallet", "token_id", "side", "size", "price"]


def tag_taker(t: pd.DataFrame) -> pd.DataFrame:
    """A fill appears once per wallet in the all-rows feed; it is a taker row if it also appears in the taker feed."""
    al, tk = t[~t.taker_feed].copy(), t[t.taker_feed]
    ntk = tk.groupby(KEY).size().rename("ntk")
    al = al.join(ntk, on=KEY)
    al["taker"] = al.groupby(KEY).cumcount() < al.ntk.fillna(0)
    return al.drop(columns=["ntk", "taker_feed"])


def main(draws: int = 2000):
    evs = json.load(open(f"{DATA}/combo_events.json"))
    rows = []
    for ev in evs:
        for m in ev.get("markets") or []:
            px = [float(x) for x in poly.jl(m.get("outcomePrices")) or []]
            fs = m.get("feeSchedule") or {}
            rows.append(dict(condition_id=m.get("conditionId"), event=str(ev["id"]), title=ev.get("title"), question=m.get("question"),
                             closed=bool(m.get("closed")), volume=float(m.get("volumeNum") or m.get("volume") or 0),
                             liquidity=float(m.get("liquidityNum") or 0), best_bid=m.get("bestBid"), best_ask=m.get("bestAsk"),
                             end_ts=_ts(m.get("endDate")), closed_ts=_ts(m.get("closedTime")), neg_risk=bool(m.get("negRisk")),
                             fee_rate=float(fs.get("rate") or 0) if isinstance(fs, dict) else 0.0,
                             winner=(0 if px[0] == 1 else 1) if len(px) == 2 and sorted(px) == [0.0, 1.0] else -1,
                             p_yes=px[0] if len(px) == 2 else np.nan, combo_status=m.get("comboStatus")))
    u = pd.DataFrame(rows).drop_duplicates("condition_id")
    u.to_csv(f"{OUT}/stage2/combo_universe.csv", index=False, float_format="%.6g")
    op = u[~u.closed].copy()
    op["spread"] = pd.to_numeric(op.best_ask, errors="coerce") - pd.to_numeric(op.best_bid, errors="coerce")
    op["mid"] = (pd.to_numeric(op.best_ask, errors="coerce") + pd.to_numeric(op.best_bid, errors="coerce")) / 2
    op["long_side_px"] = np.minimum(op.mid, 1 - op.mid)
    op["rel_spread_long_side"] = op.spread / op.long_side_px
    op.to_csv(f"{OUT}/stage2/combo_open_books.csv", index=False, float_format="%.6g")
    q = op[np.isfinite(op.spread) & (op.spread < 0.99) & (op.liquidity > 0)]
    pd.DataFrame([dict(n_open=len(op), n_open_with_live_two_sided_quote=len(q), median_spread_quoted=q.spread.median(),
                       median_rel_spread_long_side_quoted=q.rel_spread_long_side.median(), median_liquidity_quoted=q.liquidity.median(),
                       total_liquidity_quoted=q.liquidity.sum(), n_open_zero_liquidity=int((op.liquidity <= 0).sum()),
                       n_open_long_side_under_30c_quoted=int((q.long_side_px < 0.30).sum()),
                       median_rel_spread_long_side_under_30c=q.rel_spread_long_side[q.long_side_px < 0.30].median())]).to_csv(
        f"{OUT}/stage2/combo_open_summary.csv", index=False, float_format="%.6g")
    print("open combos:", len(op), op[["spread", "rel_spread_long_side", "liquidity", "volume"]].describe().round(3).to_string())
    fr = []
    for f in glob.glob(f"{DATA}/combo_trades/*.parquet"):
        t = pd.read_parquet(f)
        if len(t):
            assert not t.truncated.any()
            fr.append(tag_taker(t.drop(columns=["truncated"])))
    t = pd.concat(fr, ignore_index=True)
    t = t.merge(u[["condition_id", "event", "closed", "winner", "closed_ts", "end_ts", "fee_rate"]], on="condition_id")
    n_all = len(t)
    t = t[t.closed & (t.winner >= 0) & (t.side == "BUY")]
    pre = len(t)
    t = t[t.timestamp < t.closed_ts]                      # symmetric: drop post-close prints whatever the outcome
    print(f"fills all={n_all} resolved BUY={pre} kept(pre-close)={len(t)} markets={t.condition_id.nunique()} events={t.event.nunique()}")
    t["won"] = (t.outcome_index == t.winner).astype(int)
    t["usd"] = t.price * t["size"]
    t["fee"] = np.where(t.taker, t["size"] * t.fee_rate * t.price * (1 - t.price), 0.0)
    t["cost"] = t.usd + t.fee
    t["pnl"] = t["size"] * t.won - t.cost
    t["capd"] = t.cost * np.maximum(t.closed_ts - t.timestamp, 0) / 86400
    t["week"] = (t.closed_ts // WEEK).astype(int)
    t["band"] = pd.cut(t.price, EDGES, labels=LABELS, right=False).astype(str)
    t["side_lbl"] = np.where(t.outcome_index == 0, "YES(all legs hit)", "NO(any leg fails)")
    t["role"] = np.where(t.taker, "taker", "maker")
    out = []
    for by in (["band"], ["side_lbl"], ["side_lbl", "band"], ["band", "role"], []):
        for k, g in (t.groupby(by) if by else [("all", t)]):
            k = k if isinstance(k, tuple) else (k,)
            cells = g.groupby(["event", "week"])[["pnl", "cost", "capd"]].sum().reset_index()
            lo, hi, pp = twoway_boot(cells, "pnl", "cost", draws)
            out.append(dict(by="|".join(by) or "all", key="|".join(map(str, k)), n_fills=len(g), n_markets=g.condition_id.nunique(),
                            n_events=g.event.nunique(), usd=g.usd.sum(), avg_price=g.usd.sum() / g["size"].sum(),
                            hit_rate=(g["size"] * g.won).sum() / g["size"].sum(), roi_net=g.pnl.sum() / g.cost.sum(),
                            roi_lo=lo, roi_hi=hi, p_roi_pos=pp, lock_days=g.capd.sum() / g.cost.sum(),
                            yield_ann=365 * g.pnl.sum() / g.capd.sum() if g.capd.sum() > 0 else np.nan))
    o = pd.DataFrame(out)
    o.to_csv(f"{OUT}/stage2/combo_calibration.csv", index=False, float_format="%.6g")
    pd.set_option("display.width", 220)
    print(o.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
