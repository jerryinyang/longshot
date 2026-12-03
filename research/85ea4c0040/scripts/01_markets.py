"""Stage 2 / step 1: resolved-market universe from the Gamma API.

Pulls closed markets with end date >= START and volume >= MIN_VOL, including
event tags, and writes data/processed/markets.parquet.
Usage: python scripts/01_markets.py [--start 2025-06-01] [--min-vol 10000]
"""
import argparse, json, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import GAMMA_API, RAW, PROC, get_json

ap = argparse.ArgumentParser()
ap.add_argument("--start", default="2025-06-01")
ap.add_argument("--min-vol", type=float, default=10000)
a = ap.parse_args()

# Gamma rejects deep offsets, so use the keyset route (cursor pagination, 100 rows/page),
# partitioned into monthly end-date windows walked in parallel.
from concurrent.futures import ThreadPoolExecutor
import threading
rows, seen, lock = [], set(), threading.Lock()
months = pd.date_range(a.start, pd.Timestamp.utcnow().tz_localize(None) + pd.offsets.MonthBegin(2), freq="MS")
wins = [(x.strftime("%Y-%m-%dT00:00:00Z"), y.strftime("%Y-%m-%dT00:00:00Z")) for x, y in zip(months[:-1], months[1:])]


def walk_window(w):
    cur, n = None, 0
    while True:
        p = {"closed": "true", "limit": 100, "include_tag": "true", "volume_num_min": a.min_vol,
             "end_date_min": w[0], "end_date_max": w[1]}
        if cur:
            p["after_cursor"] = cur
        j = get_json(GAMMA_API + "/markets/keyset", p)
        js = j.get("markets") or []
        cur = j.get("next_cursor")
        with lock:
            for m in js:
                if m["id"] in seen:
                    continue
                seen.add(m["id"])
                ev = (m.get("events") or [{}])[0]
                tags = [t.get("slug") for t in (m.get("tags") or [])]
                rows.append(dict(
                    market_id=m["id"], condition_id=m.get("conditionId"), question=m.get("question"),
                    slug=m.get("slug"), outcomes=m.get("outcomes"), outcome_prices=m.get("outcomePrices"),
                    token_ids=m.get("clobTokenIds"), volume=float(m.get("volumeNum") or 0),
                    start_date=m.get("startDate"), end_date=m.get("endDate"), created_at=m.get("createdAt"),
                    closed_time=m.get("closedTime"), neg_risk=bool(m.get("negRisk")),
                    uma_status=m.get("umaResolutionStatus"), uma_statuses=m.get("umaResolutionStatuses"),
                    fee_type=m.get("feeType"), fee_schedule=json.dumps(m.get("feeSchedule")),
                    fees_enabled=m.get("feesEnabled"), tick=m.get("orderPriceMinTickSize"),
                    sports_type=m.get("sportsMarketType"), game_start=m.get("gameStartTime"),
                    group_item_title=m.get("groupItemTitle"), tags="|".join(t for t in tags if t),
                    event_id=ev.get("id"), event_slug=ev.get("slug"), event_title=ev.get("title"),
                    event_neg_risk=bool(ev.get("negRisk")), series_slug=ev.get("seriesSlug"),
                    event_finished=ev.get("finishedTimestamp"), event_volume=float(ev.get("volume") or 0)))
        n += len(js)
        if not cur or not js:
            print(f"window {w[0][:10]} rows {n} total {len(rows)}", flush=True)
            return


with ThreadPoolExecutor(8) as ex:
    list(ex.map(walk_window, wins))
df = pd.DataFrame(rows)
os.makedirs(PROC, exist_ok=True)
df.to_parquet(os.path.join(PROC, "markets.parquet"))
print(df.shape, df.neg_risk.mean())
