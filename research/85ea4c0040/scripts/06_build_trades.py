"""Stage 2 / step 6: assemble the sampled trade table with market context.

Reads data/raw/trades/*.parquet (taker feed + all-rows feed), tags each all-feed row as
taker or maker (multiset match against the taker feed), joins market metadata and writes
data/processed/trades.parquet with derived fields:
  won, usd, payout, taker fee estimate, time-to-close, post-end flags, price band.
"""
import glob, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RAW, PROC

m = pd.read_parquet(os.path.join(PROC, "sample_trades.parquet")).set_index("condition_id")
KEY = ["transaction_hash", "proxy_wallet", "token_id", "side", "size", "price"]
out = []
for i, f in enumerate(sorted(glob.glob(os.path.join(RAW, "trades", "*.parquet")))):
    t = pd.read_parquet(f)
    if t.empty or t.truncated.any():
        continue  # truncated markets would keep only the latest trades -> biased; drop
    cid = t.condition_id.iloc[0]
    if cid not in m.index:
        continue
    al, tk = t[~t.taker_feed].copy(), t[t.taker_feed]
    ntk = tk.groupby(KEY).size().rename("ntk")
    al = al.join(ntk, on=KEY)
    al["is_taker"] = al.groupby(KEY).cumcount() < al.ntk.fillna(0)
    out.append(al.drop(columns=["ntk", "taker_feed", "truncated"]))
t = pd.concat(out, ignore_index=True)
mm = m[["category", "tier", "weight", "volume", "neg_risk", "winner_index", "closed_time_ts", "end_date_ts",
        "start_date_ts", "created_at_ts", "game_start_ts", "event_finished_ts", "event_id", "fee_type",
        "fee_schedule", "question", "sports_type"]].copy()
mm["fee_rate"] = mm.fee_schedule.map(lambda s: (json.loads(s) or {}).get("rate", 0.0) if s and s != "null" else 0.0)
t = t.join(mm.drop(columns=["fee_schedule"]), on="condition_id")
t["usd"] = t["size"] * t.price
t["won"] = (t.outcome_index == t.winner_index).astype("int8")
t["fee_est"] = np.where(t.is_taker, t["size"] * t.fee_rate * t.price * (1 - t.price), 0.0)
t["ttc_h"] = (t.closed_time_ts - t.timestamp) / 3600.0
# "decision time": when the real-world outcome became knowable (best available proxy)
dec = t.event_finished_ts.where(t.event_finished_ts > 0)
dec = dec.fillna(t.end_date_ts.where(t.end_date_ts > 0)).fillna(t.closed_time_ts)
t["decision_ts"] = np.minimum(dec, t.closed_time_ts)
t["ttd_h"] = (t.decision_ts - t.timestamp) / 3600.0
# ex-ante descriptors (no outcome leakage): time to SCHEDULED end, and volume traded before this fill
t["tts_h"] = np.where(t.end_date_ts > 0, (t.end_date_ts - t.timestamp) / 3600.0, np.nan)
t = t.sort_values(["condition_id", "timestamp"], kind="stable").reset_index(drop=True)
# Gamma's market `volume` is cumulative share/pair volume (taker size), not USDC notional.
# Compute share-based cumvol_before to match Gamma's volume >= 10,000 admission rule, and
# retain cumvol_usd_before for reference.
tk_sz = t["size"].where(t.is_taker, 0.0)
t["cumvol_before"] = tk_sz.groupby(t.condition_id).cumsum() - tk_sz
tk_usd = t.usd.where(t.is_taker, 0.0)
t["cumvol_usd_before"] = tk_usd.groupby(t.condition_id).cumsum() - tk_usd
yn = m.outcomes.map(lambda x: [o.lower() for o in json.loads(x)] == ["yes", "no"])
t["label"] = np.where(t.condition_id.map(yn), np.where(t.outcome_index == 0, "YES", "NO"), "named")
t["band"] = pd.cut(t.price, [0, .005, .02, .05, .10, .15, .25, .50, .75, .90, 1.0001],
                   labels=["<0.5c", "0.5-2c", "2-5c", "5-10c", "10-15c", "15-25c", "25-50c", "50-75c", "75-90c", "90c+"]).astype(str)
t.to_parquet(os.path.join(PROC, "trades.parquet"))
print(t.shape, t.condition_id.nunique(), "markets;", f"usd={t.usd.sum()/1e6:.1f}M", "taker share", round(t.is_taker.mean(), 3))
print(t.groupby("category").agg(mkts=("condition_id", "nunique"), rows=("usd", "size"), usd_m=("usd", lambda x: x.sum() / 1e6)).round(1))
