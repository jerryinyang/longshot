"""Read-only Data API v2 pulls for Track A (public endpoints; no keys). Resumable, one parquet per key.

  python -m longshot.track_a.pull trades   --list cids.txt    --out {DATA}/x_trades  [--workers 3]
  python -m longshot.track_a.pull positions --list wallets.txt --out {DATA}/wallet_positions [--max-pages 400]
  python -m longshot.track_a.pull activity --list wallets.txt --out {DATA}/wallet_activity [--max-pages 400]

A pull that stops at --max-pages is flagged `truncated=True` in the file (rule 8: never silently censor; the
analysis reports truncated accounts separately instead of treating them as complete).
"""
from __future__ import annotations

import argparse
import os
import shutil
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd

from .. import poly

TCOLS = ["proxy_wallet", "side", "token_id", "condition_id", "size", "price", "timestamp", "outcome_index",
         "transaction_hash"]
PCOLS = ["proxy_wallet", "token_id", "condition_id", "outcome_index", "avg_price", "total_size", "current_size",
         "entry_cost_usdc", "entry_fees_usdc", "total_cost_usdc", "realized_pnl", "total_pnl", "current_price",
         "status", "first_entry_at", "last_event_at"]
ACOLS = ["type", "timestamp", "condition_id", "token_id", "outcome_index", "side", "size", "price", "usdc_size",
         "transaction_hash"]


def _frame(rows, cols):
    d = pd.DataFrame(rows)
    for c in cols:
        if c not in d.columns:
            d[c] = None
    return d[cols]


MIN_FREE = [0.0]


def pull_one(kind: str, key: str, out: str, max_pages: int | None):
    path = os.path.join(out, key + ".parquet")
    if os.path.exists(path):
        return key, -1, False
    if shutil.disk_usage(out).free < MIN_FREE[0] * 1e9:
        raise RuntimeError("free-disk guard: pull skipped")
    frames, trunc_any = [], False
    if kind == "trades":
        for tk in ("true", "false"):
            for rows, trunc in poly.data_walk("/trades", {"condition": key, "limit": 1000, "taker_only": tk}, max_pages):
                trunc_any |= trunc
                if rows:
                    d = _frame(rows, TCOLS)
                    d["taker_feed"] = tk == "true"
                    frames.append(d)
        cols = TCOLS + ["taker_feed"]
    elif kind == "positions":
        for params in ({"status": "CLOSED"}, {"status": "OPEN", "include_archived": "true"}):
            for rows, trunc in poly.data_walk("/positions", {"user": key, "limit": 1000, **params}, max_pages):
                trunc_any |= trunc
                if rows:
                    d = _frame(rows, PCOLS)
                    d["q_status"] = params["status"]
                    frames.append(d)
        cols = PCOLS + ["q_status"]
    else:
        for rows, trunc in poly.data_walk("/activity", {"user": key, "limit": 1000}, max_pages):
            trunc_any |= trunc
            if rows:
                frames.append(_frame(rows, ACOLS))
        cols = ACOLS
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=cols)
    df["truncated"] = trunc_any
    df.to_parquet(path + ".tmp", compression="zstd")
    os.replace(path + ".tmp", path)
    return key, len(df), trunc_any


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["trades", "positions", "activity"])
    ap.add_argument("--list", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-pages", type=int, default=None)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--min-free-gb", type=float, default=6.5, help="stop submitting pulls below this free disk (shared host)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    MIN_FREE[0] = a.min_free_gb
    keys = [x.strip() for x in open(a.list) if x.strip()]
    t0, done, n_rows, n_trunc = time.time(), 0, 0, 0
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(pull_one, a.kind, k, a.out, a.max_pages): k for k in keys}
        for f in as_completed(futs):
            try:
                _, n, tr = f.result()
            except Exception as e:
                print("ERR", futs[f], repr(e)[:200], flush=True)
                continue
            done += 1
            n_rows += max(n, 0)
            n_trunc += bool(tr)
            if done % 100 == 0:
                print(f"{done}/{len(keys)} rows={n_rows} truncated={n_trunc} {time.time() - t0:.0f}s", flush=True)
    print("done", done, n_rows, "truncated", n_trunc, f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
