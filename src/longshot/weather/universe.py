"""E1 step 1: resolved daily highest-temperature ladder universe from Gamma (every bin, no volume floor).

Run: python -m longshot.weather.universe --out /srv/longshot-data/e1
Writes markets_raw.parquet (one row per bin market incl. description).
"""
from __future__ import annotations

import argparse
import os

import pandas as pd

from .. import poly


def pull(start: str, end: str) -> pd.DataFrame:
    rows = []
    months = pd.date_range(start, pd.Timestamp(end) + pd.offsets.MonthBegin(1), freq="MS")
    wins = list(zip(months[:-1], months[1:]))
    seen = set()
    for a, b in wins:
        n0 = len(rows)
        for ev in poly.gamma_events({"closed": "true", "tag_slug": "weather",
                                     "end_date_min": a.strftime("%Y-%m-%dT00:00:00Z"),
                                     "end_date_max": b.strftime("%Y-%m-%dT00:00:00Z")}, max_pages=400):
            if ev.get("id") in seen:
                continue
            seen.add(ev.get("id"))
            for m in ev.get("markets") or []:
                r = poly.market_row(m, ev)
                r["event_description"] = ev.get("description")
                rows.append(r)
        print(a.date(), "rows", len(rows) - n0, "total", len(rows), flush=True)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/srv/longshot-data/e1")
    ap.add_argument("--start", default="2025-06-01")
    ap.add_argument("--end", default="2026-12-03")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    df = pull(a.start, a.end)
    df.to_parquet(os.path.join(a.out, "markets_raw.parquet"))
    print(df.shape)
