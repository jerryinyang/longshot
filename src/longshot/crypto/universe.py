"""E2 step 1: full resolved crypto price-target universe from Gamma (no volume floor).

python -m longshot.crypto.universe --out /srv/longshot-data/e2 [--start 2025-06-01 --end 2026-12-04]
"""
from __future__ import annotations

import argparse
import json
import os

import pandas as pd

from .. import poly
from ..http import get_json
from .parse import parse_market


def pull(start: str, end: str) -> pd.DataFrame:
    ud = get_json(poly.GAMMA + "/tags/slug/up-or-down")["id"]
    months = pd.date_range(start, pd.Timestamp(end) + pd.offsets.MonthBegin(1), freq="MS")
    edges = [pd.Timestamp(start)] + [m for m in months if pd.Timestamp(start) < m < pd.Timestamp(end)] + [pd.Timestamp(end)]
    rows, seen, n_updown_skipped_by_tag = [], set(), 0
    for a, b in zip(edges[:-1], edges[1:]):
        n = 0
        for ev in poly.gamma_events({"closed": "true", "tag_slug": "crypto-prices", "exclude_tag_id": ud,
                                     "end_date_min": a.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                     "end_date_max": b.strftime("%Y-%m-%dT%H:%M:%SZ")}, max_pages=5000):
            for m in ev.get("markets") or []:
                if m["id"] in seen:
                    continue
                seen.add(m["id"])
                r = poly.market_row(m, ev)
                desc = r.pop("description", "") or ""
                r["desc_head"] = desc[:700]
                r.update({"p_" + k: v for k, v in parse_market(r["question"], desc, r["series_slug"] or "", r["tags"],
                                                                 r["slug"] or "", r["neg_risk"],
                                                                 r["group_item_title"] or "").items()})
                rows.append(r)
                n += 1
        print(f"{a.date()}..{b.date()} markets {n} total {len(rows)}", flush=True)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/srv/longshot-data/e2")
    ap.add_argument("--start", default="2025-06-01")
    ap.add_argument("--end", default="2026-12-04")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    df = pull(a.start, a.end)
    for c in ("group_item_threshold", "best_bid", "best_ask", "last_trade", "day_change"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df.to_parquet(os.path.join(a.out, "universe_raw.parquet"))
    print(df.p_reason.where(~df.p_ok, "OK").value_counts().to_string())
    print(df[df.p_ok].groupby(["p_payoff", "p_asset"]).size().to_string())


if __name__ == "__main__":
    main()
