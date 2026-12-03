"""Stage 2 / step 5: wallet-level ground truth for candidate wallets.

For each wallet: all positions over full history (status CLOSED, plus the OPEN superset with
archived markets included so that unredeemed losers are not dropped) and the profile stats
card (PnL composition, rebates, reward income, fill counts).
Output: data/raw/wallet_positions/<wallet>.parquet, data/raw/wallet_stats/<wallet>.json
Usage:
  python scripts/05_pull_wallets.py --list data/processed/candidates_seed.txt [--max-pages 60]
  python scripts/05_pull_wallets.py --list data/processed/truncated_non_mm.txt --max-pages 400 --refetch-truncated --workers 8
"""
import argparse, os, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA_API, RAW, walk, get_json, jdump

ap = argparse.ArgumentParser()
ap.add_argument("--list", required=True)
ap.add_argument("--max-pages", type=int, default=60)
ap.add_argument("--workers", type=int, default=4)
ap.add_argument("--force", action="store_true", help="Re-pull even if cached parquet exists")
ap.add_argument("--refetch-truncated", action="store_true", help="Re-pull cached wallets that were truncated")
a = ap.parse_args()
COLS = ["proxy_wallet", "token_id", "condition_id", "outcome", "outcome_index", "avg_price", "total_size",
        "current_size", "entry_cost_usdc", "entry_fees_usdc", "total_cost_usdc", "realized_pnl",
        "unrealized_pnl", "total_pnl", "current_price", "status", "redeemable", "negative_risk",
        "title", "slug", "event_id", "event_slug", "end_date", "first_entry_at", "last_event_at"]
pdir, sdir = os.path.join(RAW, "wallet_positions"), os.path.join(RAW, "wallet_stats")
os.makedirs(pdir, exist_ok=True); os.makedirs(sdir, exist_ok=True)


def needs_pull(path):
    if a.force or not os.path.exists(path):
        return True
    if a.refetch_truncated:
        try:
            d = pd.read_parquet(path, columns=["trunc_closed", "trunc_open"])
            return bool(len(d) and (d.trunc_closed.any() or d.trunc_open.any()))
        except Exception:
            return True
    return False


def pull(w):
    path = os.path.join(pdir, w + ".parquet")
    if not needs_pull(path):
        return w, -1, False, 0
    frames, trunc, pages = [], {}, 0
    for st, extra in (("CLOSED", {}), ("OPEN", {"include_archived": "true"})):
        for rows, tr in walk(DATA_API + "/positions", {"user": w, "status": st, "limit": 1000, **extra}, a.max_pages):
            pages += 1
            trunc[st] = trunc.get(st, False) or tr
            if rows:
                frames.append(pd.DataFrame(rows).reindex(columns=COLS))
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=COLS)
    df["queried_wallet"] = w
    df["trunc_closed"], df["trunc_open"] = trunc.get("CLOSED", False), trunc.get("OPEN", False)
    jdump(get_json(DATA_API + "/user-stats", {"user": w}).get("data"), os.path.join(sdir, w + ".json"))
    df.to_parquet(path + ".tmp"); os.replace(path + ".tmp", path)
    still_tr = bool(trunc.get("CLOSED", False) or trunc.get("OPEN", False))
    return w, len(df), still_tr, pages


ws = [l.strip().lower() for l in open(a.list) if l.strip()]
t0, done, n, still_trunc = time.time(), 0, 0, []
with ThreadPoolExecutor(a.workers) as ex:
    futs = {ex.submit(pull, w): w for w in ws}
    for f in as_completed(futs):
        try:
            w, k, tr, pg = f.result()
        except Exception as e:
            print("ERR", futs[f], repr(e)[:200], flush=True); continue
        done += 1; n += max(k, 0)
        if tr:
            still_trunc.append((w, k, pg))
            print(f"STILL_TRUNC {w} rows={k} pages={pg}", flush=True)
        elif k >= 0 and (done <= 10 or done % 10 == 0 or pg >= 50):
            print(f"OK {done}/{len(ws)} {w[:10]} rows={k} pages={pg} {time.time()-t0:.0f}s", flush=True)
print(f"done={done}/{len(ws)} rows={n} still_truncated={len(still_trunc)} elapsed={time.time()-t0:.0f}s")
if still_trunc:
    print("Remaining truncated wallets:", still_trunc)
