"""Stage 2 / step 4: categorise markets and draw the stratified trade-pull sample.

Category = first matching rule on Gamma tags (priority order below). Strata = category x
volume tier. Markets above $10M volume are excluded from the trade sample (row counts are
impractical); they remain covered through wallet-level position pulls.
Output: data/processed/markets_cat.parquet, sample_trades.parquet (+ .txt list in
round-robin order so that an interrupted pull is still balanced across strata).
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PROC

m = pd.read_parquet(os.path.join(PROC, "markets.parquet"))
RULES = [("crypto_updown", {"up-or-down"}), ("esports", {"esports"}), ("sports", {"sports"}),
         ("weather", {"weather"}), ("geopolitics", {"geopolitics"}),
         ("elections", {"elections", "global-elections", "us-presidential-election"}),
         ("politics", {"politics"}), ("crypto_other", {"crypto", "crypto-prices"}),
         ("finance_econ", {"finance", "economy", "equities", "stocks", "business", "fed", "economics"}),
         ("tech", {"tech", "ai"}),
         ("culture", {"pop-culture", "culture", "tweets-markets", "mentions", "movies", "music", "awards"})]


def cat(tags):
    s = set(tags.split("|"))
    for name, keys in RULES:
        if s & keys:
            return name
    return "other"


m["category"] = m.tags.fillna("").map(cat)
op = m.outcome_prices.map(lambda x: json.loads(x) if x else [])
m["n_outcomes"] = op.map(len)
m["clean_binary"] = op.map(lambda x: len(x) == 2 and sorted(float(v) for v in x) == [0.0, 1.0])
m["winner_index"] = op.map(lambda x: int(np.argmax([float(v) for v in x])) if len(x) == 2 else -1)
for c in ("start_date", "end_date", "created_at", "closed_time", "game_start", "event_finished"):
    d = pd.to_datetime(m[c], utc=True, errors="coerce", format="mixed")
    m[c + "_ts"] = ((d - pd.Timestamp("1970-01-01", tz="UTC")) / pd.Timedelta(seconds=1)).fillna(-1).astype("int64")
m["tier"] = pd.cut(m.volume, [1e4, 3e4, 1e5, 3e5, 1e6, 3e6, 1e7, 1e13], labels=["10-30k", "30-100k", "100-300k", "0.3-1M", "1-3M", "3-10M", ">10M"], right=False).astype(str)
m.to_parquet(os.path.join(PROC, "markets_cat.parquet"))
print(m.groupby("category").agg(n=("volume", "size"), vol_bn=("volume", lambda x: x.sum() / 1e9), negrisk=("neg_risk", "mean"), clean=("clean_binary", "mean")).round(3))

QUOTA = {"10-30k": 60, "30-100k": 60, "100-300k": 55, "0.3-1M": 45, "1-3M": 22, "3-10M": 10}
rng = np.random.default_rng(20261203)
u = m[m.clean_binary & (m.tier != ">10M")].copy()
picks = []
for (c, t), g in u.groupby(["category", "tier"]):
    q = QUOTA[t] // (3 if c == "crypto_updown" else 1)
    k = min(len(g), max(q, 3))
    s = g.sample(k, random_state=int(rng.integers(1 << 31)))
    s = s.assign(weight=len(g) / k, order=rng.permutation(k))
    picks.append(s)
s = pd.concat(picks).sort_values(["order", "tier", "category"])
s.to_parquet(os.path.join(PROC, "sample_trades.parquet"))
s.condition_id.to_csv(os.path.join(PROC, "sample_trades.txt"), index=False, header=False)
print(len(s), s.groupby("category").size().to_dict(), f"sample vol ${s.volume.sum()/1e9:.2f}B")
