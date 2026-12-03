#!/usr/bin/env python3
"""
Stage 2 Data Ingestion Pipeline (Self-Contained, Stdlib-Only, Python 3.9+).
Collects:
  1. Multi-category Polymarket v2 leaderboard seeds (11 slices across all 9 categories)
     selected via TRUE ROUND-ROBIN INTERLEAVING so every category is represented.
  2. Expanded outcome-agnostic organic long-shot trade-flow cohort (target: 120 non-leaderboard
     wallets) sampled from both global live v2/trades and recently closed Gamma markets
     (selected purely by volume/recency, never by buyer PnL).
  3. Paginated wallet activity histories (up to 5 pages = 2,500 records/wallet) with explicit
     truncation tracking (`wallet_ingest_meta.json` recording `is_truncated` from API `has_more`).
  4. Authoritative Gamma market/event metadata queried in batches by `condition_id`
     (both open and `closed=true`) for accurate ex-ante `endDate`, `closedTime`, `volume`,
     `negRisk`, `category`, and parent `eventSlug`.

All outputs are written strictly inside ../data/ relative to this script.
"""
import concurrent.futures
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
WALLETS_DIR = DATA_DIR / "wallets"
DATA_DIR.mkdir(parents=True, exist_ok=True)
WALLETS_DIR.mkdir(parents=True, exist_ok=True)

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


def fetch_json(url: str, retries: int = 3, timeout: int = 20):
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(1.0 * (attempt + 1))
                continue
            raise
        except Exception as e:
            last_err = e
            time.sleep(0.8 * (attempt + 1))
    raise last_err


def collect_leaderboard_seeds(target_lb: int = 140):
    queries = [
        ("OVERALL", "ALL", 25),
        ("OVERALL", "MONTH", 20),
        ("OVERALL", "WEEK", 15),
        ("POLITICS", "ALL", 20),
        ("SPORTS", "ALL", 20),
        ("CRYPTO", "ALL", 20),
        ("ECONOMICS", "ALL", 20),
        ("WEATHER", "ALL", 20),
        ("CULTURE", "ALL", 20),
        ("TECH", "ALL", 20),
        ("FINANCE", "ALL", 20),
    ]
    all_lb = {}
    slice_order = []
    slice_lists = {}

    for cat, period, limit in queries:
        slice_key = f"{cat}:{period}"
        slice_order.append(slice_key)
        slice_lists[slice_key] = []
        url = (
            f"https://data-api.polymarket.com/v2/leaderboard"
            f"?category={cat}&timePeriod={period}&orderBy=PNL&limit={limit}"
        )
        try:
            res = fetch_json(url)
            for row in res.get("data", []):
                uid = (row.get("user_id") or "").lower()
                if not uid:
                    continue
                slice_lists[slice_key].append(uid)
                if uid not in all_lb:
                    all_lb[uid] = {
                        "user_id": uid,
                        "user_name": row.get("user_name") or "",
                        "cohort": "LEADERBOARD",
                        "pnl_all": None,
                        "volume_all": None,
                        "lb_categories": [],
                        "seed_sources": [],
                    }
                if cat not in all_lb[uid]["lb_categories"]:
                    all_lb[uid]["lb_categories"].append(cat)
                all_lb[uid]["seed_sources"].append(f"LB:{cat}:{period}:r{row.get('rank')}")
                if cat == "OVERALL" and period == "ALL":
                    all_lb[uid]["pnl_all"] = row.get("pnl")
                    all_lb[uid]["volume_all"] = row.get("volume")
                elif all_lb[uid]["pnl_all"] is None:
                    all_lb[uid]["pnl_all"] = row.get("pnl")
                    all_lb[uid]["volume_all"] = row.get("volume")
        except Exception as e:
            print(f"[WARN] Leaderboard {slice_key} failed: {e}", file=sys.stderr)
        time.sleep(0.12)

    # True round-robin interleaving across all 11 leaderboard slices
    selected_uids = []
    seen = set()
    max_len = max((len(v) for v in slice_lists.values()), default=0)
    for idx in range(max_len):
        for sk in slice_order:
            lst = slice_lists[sk]
            if idx < len(lst):
                uid = lst[idx]
                if uid not in seen:
                    seen.add(uid)
                    selected_uids.append(uid)
                    if len(selected_uids) >= target_lb:
                        break
        if len(selected_uids) >= target_lb:
            break

    selected_lb = {uid: all_lb[uid] for uid in selected_uids}

    # Audit per-category coverage
    cat_cov = defaultdict(lambda: [0, 0])  # [selected, total_discovered]
    for uid, info in all_lb.items():
        for cat in info["lb_categories"]:
            cat_cov[cat][1] += 1
            if uid in selected_lb:
                cat_cov[cat][0] += 1
    print(
        f"[INFO] Leaderboard round-robin selected {len(selected_lb)}/{len(all_lb)} "
        f"unique wallets across {len(queries)} slices:"
    )
    for cat in sorted(cat_cov.keys()):
        sel_c, tot_c = cat_cov[cat]
        print(f"  LB category {cat:10s}: {sel_c:2d}/{tot_c:2d} selected ({100.0*sel_c/max(1,tot_c):5.1f}%)")
    return selected_lb, all_lb, {k: {"selected": v[0], "discovered": v[1]} for k, v in cat_cov.items()}


def collect_organic_longshot_seeds(exclude_lb_uids: set, target_total: int = 120):
    """
    Assemble an outcome-agnostic organic long-shot cohort via two blind channels:
      1. Global live v2/trades tape (up to 25 pages = 12,500 recent fills)
      2. Stratified sample of recently closed high-volume Gamma markets (queried via
         v2/trades?condition_id=... completely blind to buyer outcome/PnL).
    """
    organic = {}
    live_target = min(85, target_total)

    # Channel 1: Global recent trade tape
    cursor = None
    pages_used = 0
    for page in range(35):
        url = "https://data-api.polymarket.com/v2/trades?limit=500"
        if cursor:
            url += "&cursor=" + urllib.parse.quote(cursor)
        try:
            res = fetch_json(url)
        except Exception as e:
            print(f"[WARN] Organic global trades page {page} failed: {e}", file=sys.stderr)
            break
        pages_used += 1
        rows = res.get("data", [])
        for r in rows:
            if r.get("side") != "BUY":
                continue
            p = float(r.get("price") or 0)
            sz = float(r.get("size") or 0)
            notional = p * sz
            if 0.005 <= p <= 0.25 and notional >= 15.0:
                uid = (r.get("proxy_wallet") or "").lower()
                if uid and uid not in exclude_lb_uids and uid not in organic:
                    organic[uid] = {
                        "user_id": uid,
                        "user_name": r.get("name") or r.get("pseudonym") or "",
                        "cohort": "ORGANIC_FLOW",
                        "pnl_all": None,
                        "volume_all": None,
                        "lb_categories": [],
                        "seed_sources": [f"ORGANIC_LIVE:p={p:.3f}:usd={notional:.0f}"],
                    }
                    if len(organic) >= live_target:
                        break
        if len(organic) >= live_target:
            break
        pag = res.get("pagination") or {}
        cursor = pag.get("next_cursor")
        if not pag.get("has_more") or not cursor:
            break
        time.sleep(0.10)

    n_from_live = len(organic)
    print(f"[INFO] Organic Channel 1 (global live tape, {pages_used} pages): {n_from_live} unique wallets.")

    # Channel 2: Stratified closed high-volume Gamma markets (blind to buyer outcome)
    if len(organic) < target_total:
        closed_cids = []
        for url in (
            "https://gamma-api.polymarket.com/markets?closed=true&order=volume&ascending=false&limit=100&offset=0",
            "https://gamma-api.polymarket.com/markets?closed=true&order=volume&ascending=false&limit=100&offset=100",
            "https://gamma-api.polymarket.com/markets?closed=true&order=closedTime&ascending=false&limit=100&offset=0",
        ):
            try:
                mkts = fetch_json(url)
                for m in mkts:
                    vol = float(m.get("volume") or 0)
                    cid = (m.get("conditionId") or "").lower()
                    if cid and vol >= 5000.0:
                        closed_cids.append((cid, m.get("slug") or ""))
            except Exception as e:
                print(f"[WARN] Closed Gamma scan failed: {e}", file=sys.stderr)
            time.sleep(0.10)

        # Deduplicate while preserving recency order
        seen_cids = set()
        uniq_cids = []
        for cid, sl in closed_cids:
            if cid not in seen_cids:
                seen_cids.add(cid)
                uniq_cids.append((cid, sl))

        markets_scanned = 0
        for cid, sl in uniq_cids[:80]:
            if len(organic) >= target_total:
                break
            url = f"https://data-api.polymarket.com/v2/trades?condition_id={cid}&limit=150"
            try:
                res = fetch_json(url, retries=2, timeout=15)
            except Exception:
                continue
            markets_scanned += 1
            added_this_mkt = 0
            for r in res.get("data", []):
                if r.get("side") != "BUY":
                    continue
                p = float(r.get("price") or 0)
                sz = float(r.get("size") or 0)
                notional = p * sz
                if 0.005 <= p <= 0.25 and notional >= 15.0:
                    uid = (r.get("proxy_wallet") or "").lower()
                    if uid and uid not in exclude_lb_uids and uid not in organic:
                        organic[uid] = {
                            "user_id": uid,
                            "user_name": r.get("name") or r.get("pseudonym") or "",
                            "cohort": "ORGANIC_FLOW",
                            "pnl_all": None,
                            "volume_all": None,
                            "lb_categories": [],
                            "seed_sources": [f"ORGANIC_CLOSED_MKT:p={p:.3f}:usd={notional:.0f}"],
                        }
                        added_this_mkt += 1
                        if added_this_mkt >= 4 or len(organic) >= target_total:
                            break
            time.sleep(0.08)

        print(
            f"[INFO] Organic Channel 2 ({markets_scanned} recently closed markets): "
            f"+{len(organic) - n_from_live} wallets (total organic={len(organic)})."
        )

    return organic


def fetch_wallet_activity(uid: str, cohort: str, max_pages: int = 5, page_limit: int = 500, existing_meta: dict = None):
    out_file = WALLETS_DIR / f"{uid}.json"
    # Reuse cache ONLY if already ingested under v2 meta with >= max_pages capacity (or not truncated)
    if out_file.exists() and existing_meta and existing_meta.get("max_pages_cap", 0) >= max_pages:
        try:
            recs = json.loads(out_file.read_text())
            if isinstance(recs, list) and len(recs) == existing_meta.get("n_records"):
                meta_copy = dict(existing_meta)
                meta_copy["cohort"] = cohort
                return uid, len(recs), meta_copy
        except Exception:
            pass

    records = []
    cursor = None
    pages_fetched = 0
    is_truncated = False
    for _ in range(max_pages):
        url = f"https://data-api.polymarket.com/v2/activity?user={uid}&limit={page_limit}"
        if cursor:
            url += "&cursor=" + urllib.parse.quote(cursor)
        try:
            res = fetch_json(url, retries=3, timeout=20)
        except Exception as e:
            print(f"[WARN] Activity {uid[:10]} page {pages_fetched} failed: {e}", file=sys.stderr)
            break
        data = res.get("data", [])
        records.extend(data)
        pages_fetched += 1
        pag = res.get("pagination") or {}
        cursor = pag.get("next_cursor")
        has_more = bool(pag.get("has_more"))
        if not has_more or not cursor or len(data) < page_limit:
            is_truncated = False
            break
        is_truncated = True

    ts_vals = [float(r.get("timestamp")) for r in records if r.get("timestamp") is not None]
    meta = {
        "user_id": uid,
        "cohort": cohort,
        "n_records": len(records),
        "pages_fetched": pages_fetched,
        "max_pages_cap": max_pages,
        "is_truncated": is_truncated,
        "oldest_ts": min(ts_vals) if ts_vals else None,
        "newest_ts": max(ts_vals) if ts_vals else None,
    }
    out_file.write_text(json.dumps(records))
    return uid, len(records), meta


def fetch_gamma_batch_by_cids(cids: list):
    """Fetch authoritative Gamma metadata for a batch of condition_ids (both open and closed)."""
    found = {}
    qs = "&".join("condition_ids=" + urllib.parse.quote(c) for c in cids)
    for closed_flag in ("", "&closed=true"):
        url = f"https://gamma-api.polymarket.com/markets?{qs}{closed_flag}&limit=50"
        try:
            res = fetch_json(url, retries=3, timeout=20)
            if isinstance(res, list):
                for m in res:
                    cid = (m.get("conditionId") or "").lower()
                    if not cid:
                        continue
                    evs = m.get("events") or []
                    ev0 = evs[0] if evs else {}
                    found[cid] = {
                        "id": m.get("id"),
                        "conditionId": cid,
                        "slug": m.get("slug"),
                        "question": m.get("question"),
                        "outcomes": m.get("outcomes"),
                        "outcomePrices": m.get("outcomePrices"),
                        "closed": m.get("closed"),
                        "active": m.get("active"),
                        "closedTime": m.get("closedTime"),
                        "endDate": m.get("endDate"),
                        "startDate": m.get("startDate"),
                        "createdAt": m.get("createdAt"),
                        "volume": m.get("volume"),
                        "liquidity": m.get("liquidity"),
                        "negRisk": m.get("negRisk"),
                        "negRiskMarketID": m.get("negRiskMarketID"),
                        "clobTokenIds": m.get("clobTokenIds"),
                        "category": m.get("category") or ev0.get("category"),
                        "eventSlug": ev0.get("slug"),
                        "eventTitle": ev0.get("title"),
                        "events": [
                            {
                                "slug": e.get("slug"),
                                "title": e.get("title"),
                                "negRisk": e.get("negRisk"),
                                "category": e.get("category"),
                            }
                            for e in evs[:1]
                        ],
                    }
        except Exception as e:
            print(f"[WARN] Gamma batch ({len(cids)} cids, closed={bool(closed_flag)}) failed: {e}", file=sys.stderr)
    return found


def main():
    t0 = time.time()
    selected_lb, all_lb_discovered, lb_cat_coverage = collect_leaderboard_seeds(target_lb=140)
    # Exclude ALL discovered leaderboard wallets from organic cohort so organic is strictly non-leaderboard
    org_wallets = collect_organic_longshot_seeds(set(all_lb_discovered.keys()), target_total=120)

    selected_seeds = {}
    selected_seeds.update(selected_lb)
    selected_seeds.update(org_wallets)
    selected_uids = list(selected_seeds.keys())

    # Save wallet_seeds.json with cohort metadata and audit summary
    (DATA_DIR / "wallet_seeds.json").write_text(json.dumps(selected_seeds, indent=2))

    # Remove stale wallet files from prior runs not in the current cohort so data/wallets/ stays clean
    selected_set = set(selected_uids)
    removed_stale = 0
    for wf in WALLETS_DIR.glob("*.json"):
        if wf.stem.lower() not in selected_set:
            wf.unlink()
            removed_stale += 1
    if removed_stale:
        print(f"[INFO] Cleaned up {removed_stale} stale wallet cache files outside the active cohort.")

    ingest_meta_path = DATA_DIR / "wallet_ingest_meta.json"
    existing_ingest_meta = json.loads(ingest_meta_path.read_text()) if ingest_meta_path.exists() else {}
    existing_wallets_meta = existing_ingest_meta.get("wallets", {}) if isinstance(existing_ingest_meta, dict) else {}

    max_pages = 5
    print(
        f"[INFO] Fetching activity for {len(selected_uids)} wallets "
        f"(LB={len(selected_lb)}, ORGANIC={len(org_wallets)}, max {max_pages * 500:,} records/wallet)..."
    )
    total_records = 0
    done = 0
    new_wallets_meta = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [
            ex.submit(
                fetch_wallet_activity,
                uid,
                selected_seeds[uid]["cohort"],
                max_pages,
                500,
                existing_wallets_meta.get(uid),
            )
            for uid in selected_uids
        ]
        for fut in concurrent.futures.as_completed(futs):
            uid, cnt, wmeta = fut.result()
            total_records += cnt
            new_wallets_meta[uid] = wmeta
            done += 1
            if done % 40 == 0 or done == len(selected_uids):
                print(
                    f"  activity progress: {done}/{len(selected_uids)} wallets, "
                    f"{total_records:,} records ({time.time() - t0:.1f}s)"
                )

    n_trunc_lb = sum(1 for m in new_wallets_meta.values() if m["cohort"] == "LEADERBOARD" and m["is_truncated"])
    n_trunc_org = sum(1 for m in new_wallets_meta.values() if m["cohort"] == "ORGANIC_FLOW" and m["is_truncated"])
    ingest_summary = {
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "max_pages_per_wallet": max_pages,
        "max_records_per_wallet": max_pages * 500,
        "n_wallets_total": len(selected_uids),
        "n_leaderboard": len(selected_lb),
        "n_organic_flow": len(org_wallets),
        "n_truncated_leaderboard": n_trunc_lb,
        "n_truncated_organic_flow": n_trunc_org,
        "total_activity_records": total_records,
        "leaderboard_category_coverage": lb_cat_coverage,
        "wallets": new_wallets_meta,
    }
    ingest_meta_path.write_text(json.dumps(ingest_summary, indent=2))
    print(
        f"[INFO] Truncation audit: LB truncated={n_trunc_lb}/{len(selected_lb)}, "
        f"ORGANIC truncated={n_trunc_org}/{len(org_wallets)}"
    )

    # Gather ALL unique non-dust long-shot condition_ids across the active wallet cohort
    cid_counts = defaultdict(int)
    for uid in selected_uids:
        fp = WALLETS_DIR / f"{uid}.json"
        if not fp.exists():
            continue
        recs = json.loads(fp.read_text())
        pos_buys = defaultdict(lambda: [0.0, 0.0])
        for r in recs:
            if r.get("type") == "TRADE" and r.get("side") == "BUY":
                cid = (r.get("condition_id") or "").lower()
                oidx = r.get("outcome_index", 0)
                sz = float(r.get("size") or 0)
                p = float(r.get("price") or 0)
                usdc = float(r.get("usdc_size") or (sz * p))
                pos_buys[(cid, oidx)][0] += sz
                pos_buys[(cid, oidx)][1] += usdc
        for (cid, _), (sh, usdc) in pos_buys.items():
            if cid and sh > 0 and usdc >= 10.0:
                vwap = usdc / sh
                if 0.005 <= vwap <= 0.25:
                    cid_counts[cid] += 1

    # Batch-fetch authoritative Gamma metadata by condition_id (keyed by lowercase condition_id)
    meta_path = DATA_DIR / "markets_meta.json"
    existing_meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    # Migrate any legacy slug-keyed cache cleanly into condition_id-keyed cache
    markets_meta = {}
    for k, v in existing_meta.items():
        if isinstance(v, dict):
            cid = (v.get("conditionId") or (k if k.startswith("0x") else "")).lower()
            if cid and "eventSlug" in v:
                markets_meta[cid] = v

    todo_cids = [c for c, _ in sorted(cid_counts.items(), key=lambda x: -x[1]) if c not in markets_meta]
    batches = [todo_cids[i : i + 20] for i in range(0, len(todo_cids), 20)]
    print(
        f"[INFO] Fetching authoritative Gamma metadata for {len(todo_cids)} unique non-dust LS "
        f"condition_ids ({len(batches)} batches of 20)..."
    )

    newly_found = 0
    done_b = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(fetch_gamma_batch_by_cids, b) for b in batches]
        for fut in concurrent.futures.as_completed(futs):
            res_map = fut.result()
            markets_meta.update(res_map)
            newly_found += len(res_map)
            done_b += 1
            if done_b % 25 == 0 or done_b == len(batches):
                print(
                    f"  Gamma batch progress: {done_b}/{len(batches)} "
                    f"(matched={newly_found}/{len(todo_cids)}, {time.time() - t0:.1f}s)"
                )

    meta_path.write_text(json.dumps(markets_meta))
    matched_active = sum(1 for c in cid_counts if c in markets_meta)
    print(
        f"[DONE] Ingestion complete in {time.time() - t0:.1f}s. "
        f"Wallets={len(selected_uids)} (LB={len(selected_lb)}, ORG={len(org_wallets)}), "
        f"Activity={total_records:,}, GammaMatched={matched_active}/{len(cid_counts)} ({100.0*matched_active/max(1,len(cid_counts)):.1f}%)"
    )


if __name__ == "__main__":
    main()
