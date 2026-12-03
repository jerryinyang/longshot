"""Stage 2 / step 2: per-market positions (all wallets) and trades.

For each condition id in a market list, pulls
  * positions (OPEN superset + CLOSED) -> one row per wallet x outcome token, with
    avg entry price, size, cost, realized/total PnL, first/last event time;
  * optionally trades (taker rows, and all rows incl. makers) for trade-level work.
Output: parquet shards under data/raw/positions/ and data/raw/trades/. Resumable.

Usage: python scripts/02_pull_market_data.py --list data/processed/sample_positions.txt --what positions
       python scripts/02_pull_market_data.py --list data/processed/sample_trades.txt --what trades --max-pages 120
"""
import argparse, os, sys, time, hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA_API, RAW, walk

ap = argparse.ArgumentParser()
ap.add_argument("--list", required=True)
ap.add_argument("--what", choices=["positions", "trades"], required=True)
ap.add_argument("--max-pages", type=int, default=400)
ap.add_argument("--workers", type=int, default=6)
a = ap.parse_args()

PCOLS = ["proxy_wallet", "token_id", "condition_id", "outcome_index", "avg_price", "total_size",
         "current_size", "entry_cost_usdc", "entry_fees_usdc", "total_cost_usdc", "realized_pnl",
         "total_pnl", "current_price", "status", "first_entry_at", "last_event_at", "name"]
TCOLS = ["proxy_wallet", "side", "token_id", "condition_id", "size", "price", "timestamp",
         "outcome_index", "transaction_hash"]
out = os.path.join(RAW, a.what)
os.makedirs(out, exist_ok=True)


def pull(cid):
    path = os.path.join(out, cid + ".parquet")
    if os.path.exists(path):
        return cid, -1, False
    frames, trunc_any = [], False
    if a.what == "positions":
        for st in ("OPEN", "CLOSED"):
            for rows, trunc in walk(DATA_API + "/positions", {"condition": cid, "status": st, "limit": 1000}, a.max_pages):
                trunc_any |= trunc
                if rows:
                    frames.append(pd.DataFrame(rows)[PCOLS])
    else:
        for tk in ("true", "false"):
            for rows, trunc in walk(DATA_API + "/trades", {"condition": cid, "limit": 1000, "taker_only": tk}, a.max_pages):
                trunc_any |= trunc
                if rows:
                    d = pd.DataFrame(rows)[TCOLS]
                    d["taker_feed"] = tk == "true"
                    frames.append(d)
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=PCOLS if a.what == "positions" else TCOLS)
    df["truncated"] = trunc_any
    df.to_parquet(path + ".tmp")
    os.replace(path + ".tmp", path)
    return cid, len(df), trunc_any


cids = [l.strip() for l in open(a.list) if l.strip()]
t0, done, nrows = time.time(), 0, 0
with ThreadPoolExecutor(a.workers) as ex:
    futs = {ex.submit(pull, c): c for c in cids}
    for f in as_completed(futs):
        try:
            cid, n, tr = f.result()
        except Exception as e:
            print("ERR", futs[f], repr(e)[:200], flush=True)
            continue
        done += 1
        nrows += max(n, 0)
        if done % 50 == 0 or tr:
            print(f"{done}/{len(cids)} rows={nrows} trunc={tr} {time.time()-t0:.0f}s", flush=True)
print("done", done, nrows, f"{time.time()-t0:.0f}s")
