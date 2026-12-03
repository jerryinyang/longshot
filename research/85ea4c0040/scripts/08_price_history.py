"""Stage 2 / step 8: price-path sample for market-snapshot calibration and path statistics.

Draws up to N markets per category (life >= 2 days, clean binary resolution), pulls the
permanent 3-hour price series of outcome token 0 (token 1 is its complement), and stores
one row per observation. Used for calibration at fixed horizons before close and for
probability-expansion statistics (how often a token seen at <=10c later trades at k x).
Output: data/processed/price_paths.parquet, sample_paths.parquet
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA_API, PROC, RAW, walk

N = int(sys.argv[1]) if len(sys.argv) > 1 else 600
m = pd.read_parquet(os.path.join(PROC, "markets_cat.parquet"))
m = m[m.clean_binary & (m.closed_time_ts - m.start_date_ts >= 2 * 86400) & (m.start_date_ts > 0)]
s = pd.concat([g.sample(min(N, len(g)), random_state=11).assign(weight=len(g) / min(N, len(g))) for _, g in m.groupby("category")])
s["token0"] = s.token_ids.map(lambda x: json.loads(x)[0])
s.to_parquet(os.path.join(PROC, "sample_paths.parquet"))
out = os.path.join(RAW, "paths"); os.makedirs(out, exist_ok=True)


def pull(r):
    path = os.path.join(out, r.condition_id + ".parquet")
    if os.path.exists(path):
        return 0
    pts = []
    for rows, _ in walk(DATA_API + "/prices-history", {"token_id": r.token0, "interval": "max", "bucket_seconds": 10800}, 5):
        pts += rows
    d = pd.DataFrame(pts, columns=["timestamp", "price", "resolution_seconds"])
    d["condition_id"] = r.condition_id
    d.to_parquet(path)
    return len(d)


t0, k = time.time(), 0
with ThreadPoolExecutor(3) as ex:
    futs = [ex.submit(pull, r) for r in s.itertuples()]
    for i, f in enumerate(as_completed(futs)):
        try:
            k += f.result()
        except Exception as e:
            print("ERR", repr(e)[:150], flush=True)
        if i % 200 == 0:
            print(i, len(futs), k, f"{time.time()-t0:.0f}s", flush=True)
import glob
pd.concat([pd.read_parquet(f) for f in glob.glob(os.path.join(out, "*.parquet"))], ignore_index=True).to_parquet(os.path.join(PROC, "price_paths.parquet"))
print("done", k)
