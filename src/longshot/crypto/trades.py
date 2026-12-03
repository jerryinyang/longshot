"""E2 step 4: taker trade tape per market (Data API v2 /trades, taker_only=true), compact shards.

python -m longshot.crypto.trades --out /srv/longshot-data/e2 --workers 4
Reads {out}/universe.parquet (in-scope markets), writes {out}/trades/{condition_id}.parquet with
columns ts, oi (outcome_index of the token traded), buy (taker side BUY), price, size, tx (hash prefix).
Resumable (existing shards skipped).
"""
from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd

from .. import poly

COLS = ["ts", "oi", "buy", "price", "size", "tx"]


def pull_one(cid: str, out_dir: str, max_pages: int) -> tuple[str, int, bool]:
    path = os.path.join(out_dir, cid + ".parquet")
    if os.path.exists(path):
        return cid, -1, False
    rows, trunc_any = [], False
    for page, trunc in poly.data_walk("/trades", {"condition": cid, "limit": 1000, "taker_only": "true"}, max_pages):
        trunc_any |= trunc
        for r in page:
            rows.append((int(r["timestamp"]), int(r["outcome_index"]), r["side"] == "BUY", float(r["price"]),
                         float(r["size"]), (r.get("transaction_hash") or "")[2:18]))
    df = pd.DataFrame(rows, columns=COLS)
    df = df.astype({"ts": "int64", "oi": "int8", "buy": "bool", "price": "float32", "size": "float32"})
    df = df.sort_values("ts", kind="stable").reset_index(drop=True)
    df.attrs = {}
    df["truncated"] = trunc_any
    df.to_parquet(path + ".tmp", compression="zstd")
    os.replace(path + ".tmp", path)
    return cid, len(df), trunc_any


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/srv/longshot-data/e2")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-pages", type=int, default=600)
    a = ap.parse_args()
    u = pd.read_parquet(os.path.join(a.out, "universe.parquet"))
    cids = u.sort_values("end_ts").condition_id.dropna().unique().tolist()
    d = os.path.join(a.out, "trades")
    os.makedirs(d, exist_ok=True)
    t0, done, n, ntr = time.time(), 0, 0, 0
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(pull_one, c, d, a.max_pages): c for c in cids}
        for f in as_completed(futs):
            try:
                _, k, tr = f.result()
            except Exception as e:
                print("ERR", futs[f], repr(e)[:200], flush=True)
                continue
            done += 1
            n += max(k, 0)
            ntr += int(tr)
            if done % 250 == 0:
                print(f"{done}/{len(cids)} rows={n} truncated={ntr} {time.time()-t0:.0f}s", flush=True)
    print("done", done, n, ntr, f"{time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
