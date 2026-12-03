"""E1 step 5: per-event trade tape (Data API v2 /trades?event_id=..., taker feed + all-rows feed).

Each all-feed row is tagged taker/maker by multiset match against the taker feed (same key as
research/85ea4c0040/scripts/06_build_trades.py). Slim per-event parquet shards; resumable.
Events are processed in a fixed pseudo-random order (md5 of event_id) so that a time-truncated pull is an
unbiased random sample of city-dates (never selected on outcome).

Run: python -m longshot.weather.pull_trades --out /srv/longshot-data/e1 --workers 4 [--max-events N]
"""
from __future__ import annotations

import argparse
import hashlib
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd

from .. import poly

KEY = ["transaction_hash", "proxy_wallet", "token_id", "side", "size", "price"]
COLS = KEY + ["timestamp"]


def order_key(eid: str) -> str:
    return hashlib.md5(str(eid).encode()).hexdigest()


def pull_event(eid: str, out: str, max_pages: int = 400):
    path = os.path.join(out, f"{eid}.parquet")
    if os.path.exists(path):
        return eid, -1
    fr = {}
    for tk in ("true", "false"):
        rows_all = []
        for rows, trunc in poly.data_walk("/trades", {"event_id": eid, "limit": 1000, "taker_only": tk}, max_pages):
            rows_all += [{c: r.get(c) for c in COLS} for r in rows]
            if trunc:
                raise RuntimeError("truncated")
        fr[tk] = pd.DataFrame(rows_all, columns=COLS)
    al, tk = fr["false"], fr["true"]
    if len(al):
        ntk = tk.groupby(KEY).size().rename("ntk")
        al = al.join(ntk, on=KEY)
        al["is_taker"] = al.groupby(KEY).cumcount() < al.ntk.fillna(0)
        # trade id within tx so complementary fills of one transaction are never double counted downstream
        al["tx"] = pd.factorize(al.transaction_hash)[0].astype("int32")
        al = al.drop(columns=["ntk", "transaction_hash", "proxy_wallet"])
        al["size"] = al["size"].astype("float32")
        al["price"] = al["price"].astype("float32")
        al["timestamp"] = al["timestamp"].astype("int64")
        al["is_buy"] = al.side == "BUY"
        al = al.drop(columns=["side"])
    else:
        al = pd.DataFrame(columns=["token_id", "size", "price", "timestamp", "is_taker", "tx", "is_buy"])
    al.to_parquet(path + ".tmp")
    os.replace(path + ".tmp", path)
    return eid, len(al)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/srv/longshot-data/e1")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-events", type=int, default=0)
    a = ap.parse_args()
    ev = pd.read_parquet(os.path.join(a.out, "events.parquet"), columns=["event_id"])
    ids = sorted(ev.event_id.astype(str), key=order_key)
    if a.max_events:
        ids = ids[:a.max_events]
    od = os.path.join(a.out, "trades")
    os.makedirs(od, exist_ok=True)
    t0, done, n = time.time(), 0, 0
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(pull_event, e, od): e for e in ids}
        for f in as_completed(futs):
            try:
                _, k = f.result()
            except Exception as e:
                print("ERR", futs[f], repr(e)[:160], flush=True)
                continue
            done += 1
            n += max(k, 0)
            if done % 200 == 0:
                print(f"{done}/{len(ids)} rows={n} {time.time()-t0:.0f}s", flush=True)
    print("done", done, n, f"{time.time()-t0:.0f}s")
