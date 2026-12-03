#!/usr/bin/env python3
"""
Enrich all non-dust long-shot condition_ids across cached wallets with authoritative
resolution ground truth from CLOB API (`https://clob.polymarket.com/markets/{cid}`).
Eliminates redemption-selection bias by resolving losing hold-to-resolution positions
(which produce no on-chain REDEEM event) alongside winning ones.
"""
import concurrent.futures
import json
import os
import ssl
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
WALLETS_DIR = DATA_DIR / "wallets"
OUT_PATH = DATA_DIR / "clob_markets_meta.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ResearchPipeline/2.0)",
    "Accept": "application/json",
}


def make_ssl_context():
    cafile = "/etc/ssl/cert.pem" if os.path.exists("/etc/ssl/cert.pem") else None
    ctx = ssl.create_default_context(cafile=cafile)
    env_ca = os.environ.get("SSL_CERT_FILE")
    if env_ca and os.path.exists(env_ca) and env_ca != cafile:
        ctx.load_verify_locations(cafile=env_ca)
    return ctx


SSL_CTX = make_ssl_context()


def fetch_clob_market(cid: str):
    url = f"https://clob.polymarket.com/markets/{cid}"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=12, context=SSL_CTX) as r:
                d = json.loads(r.read().decode("utf-8"))
                return cid, {
                    "condition_id": cid,
                    "closed": bool(d.get("closed")),
                    "active": bool(d.get("active")),
                    "neg_risk": bool(d.get("neg_risk")),
                    "end_date_iso": d.get("end_date_iso"),
                    "game_start_time": d.get("game_start_time"),
                    "question": d.get("question"),
                    "market_slug": d.get("market_slug"),
                    "tags": d.get("tags") or [],
                    "tokens": [
                        {
                            "token_id": str(t.get("token_id") or ""),
                            "outcome": t.get("outcome"),
                            "winner": t.get("winner"),
                            "price": t.get("price"),
                        }
                        for t in (d.get("tokens") or [])
                    ],
                }
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return cid, {"condition_id": cid, "not_found": True}
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(0.8 * (attempt + 1))
                continue
            return cid, None
        except Exception:
            time.sleep(0.5 * (attempt + 1))
    return cid, None


def main():
    t0 = time.time()
    cache = json.loads(OUT_PATH.read_text()) if OUT_PATH.exists() else {}

    # Gather all condition_ids with >= $10 buy in [0.005, 0.25] across active wallets
    cid_counts = defaultdict(int)
    for wf in sorted(WALLETS_DIR.glob("*.json")):
        recs = json.loads(wf.read_text())
        pos_buys = defaultdict(lambda: [0.0, 0.0])  # (cid, oidx) -> [shares, usdc]
        for r in recs:
            if r.get("type") == "TRADE" and r.get("side") == "BUY":
                cid = (r.get("condition_id") or "").lower()
                oidx = r.get("outcome_index", 0)
                sz = float(r.get("size") or 0)
                p = float(r.get("price") or 0)
                usdc = float(r.get("usdc_size") or (sz * p))
                pos_buys[(cid, oidx)][0] += sz
                pos_buys[(cid, oidx)][1] += usdc
        for (cid, oidx), (sh, usdc) in pos_buys.items():
            if cid and sh > 0 and usdc >= 10.0:
                vwap = usdc / sh
                if 0.005 <= vwap <= 0.25:
                    cid_counts[cid] += 1

    # Also re-check previously unresolved (open) cached markets so newly resolved ones are fresh
    todo = [
        c
        for c, _ in sorted(cid_counts.items(), key=lambda x: -x[1])
        if c not in cache or (not cache[c].get("closed") and not cache[c].get("not_found"))
    ]
    print(f"[INFO] Found {len(cid_counts)} unique non-dust LS condition_ids ({len(todo)} to fetch/refresh from CLOB API)...")

    ok = 0
    nf = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        futs = [ex.submit(fetch_clob_market, cid) for cid in todo]
        done = 0
        for fut in concurrent.futures.as_completed(futs):
            cid, res = fut.result()
            if res is not None:
                cache[cid] = res
                if res.get("not_found"):
                    nf += 1
                else:
                    ok += 1
            done += 1
            if done % 400 == 0 or done == len(todo):
                print(f"  progress: {done}/{len(todo)} (ok={ok}, 404={nf}, {time.time() - t0:.1f}s)")
                OUT_PATH.write_text(json.dumps(cache))

    # Prune stale cids not touched by active cohort to keep cache clean
    active_cache = {c: cache[c] for c in cid_counts if c in cache}
    OUT_PATH.write_text(json.dumps(active_cache))
    resolved_cnt = sum(1 for v in active_cache.values() if not v.get("not_found"))
    nf_total = sum(1 for v in active_cache.values() if v.get("not_found"))
    print(
        f"[DONE] CLOB resolution cache saved: {len(active_cache)} active entries "
        f"({resolved_cnt} matched, {nf_total} 404s) in {time.time() - t0:.1f}s."
    )


if __name__ == "__main__":
    main()
