"""E2 step 2: reference data — Binance spot 1m klines (resolution source) and Deribit DVOL (BTC/ETH).

python -m longshot.crypto.refdata --out /srv/longshot-data/e2 --symbols BTCUSDT,ETHUSDT,...
Resumable: one parquet per symbol-month under ref/klines/SYMBOL/YYYY-MM.parquet.
"""
from __future__ import annotations

import argparse
import os
import time

import numpy as np
import pandas as pd

from ..http import get_json

BINANCE = "https://api.binance.com/api/v3/klines"
DERIBIT = "https://www.deribit.com/api/v2/public/get_volatility_index_data"


def klines_month(sym: str, month: pd.Timestamp) -> pd.DataFrame:
    start = int(month.timestamp() * 1000)
    end = int(min((month + pd.offsets.MonthBegin(1)).timestamp(), time.time()) * 1000)
    rows, cur = [], start
    while cur < end:
        js = get_json(BINANCE, {"symbol": sym, "interval": "1m", "startTime": cur, "endTime": end - 1, "limit": 1000},
                      timeout=30)
        if not js:
            break
        rows.extend((k[0] // 1000, float(k[1]), float(k[2]), float(k[3]), float(k[4])) for k in js)
        cur = js[-1][0] + 60_000
        time.sleep(0.12)
    df = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close"])
    df["ts"] = df.ts.astype("int64")
    return df


def pull_klines(out: str, symbols: list[str], start: str, end: str):
    now_month = pd.Timestamp.utcnow().tz_localize(None).to_period("M")
    for sym in symbols:
        d = os.path.join(out, "ref", "klines", sym)
        os.makedirs(d, exist_ok=True)
        for m in pd.date_range(start, end, freq="MS"):
            p = os.path.join(d, m.strftime("%Y-%m") + ".parquet")
            if os.path.exists(p) and m.to_period("M") != now_month:
                continue
            try:
                df = klines_month(sym, m)
            except Exception as e:
                print("ERR", sym, m.date(), str(e)[:150], flush=True)
                break
            if len(df):
                df.to_parquet(p + ".tmp")
                os.replace(p + ".tmp", p)
            print(sym, m.strftime("%Y-%m"), len(df), flush=True)


def pull_dvol(out: str, start: str, end: str):
    os.makedirs(os.path.join(out, "ref"), exist_ok=True)
    for cur in ("BTC", "ETH"):
        s, e = int(pd.Timestamp(start).timestamp() * 1000), int(min(pd.Timestamp(end).timestamp(), time.time()) * 1000)
        rows, hi = [], e
        while hi > s:
            r = get_json(DERIBIT, {"currency": cur, "start_timestamp": s, "end_timestamp": hi, "resolution": "3600"},
                         timeout=30)["result"]
            data = r.get("data") or []
            if not data:
                break
            rows.extend(data)
            cont = r.get("continuation")
            if not cont or cont >= hi:
                break
            hi = cont
            time.sleep(0.2)
        df = pd.DataFrame(rows, columns=["ts_ms", "open", "high", "low", "close"]).drop_duplicates("ts_ms").sort_values("ts_ms")
        df["ts"] = (df.ts_ms // 1000).astype("int64")
        df[["ts", "open", "high", "low", "close"]].to_parquet(os.path.join(out, "ref", f"dvol_{cur}.parquet"))
        print("dvol", cur, len(df), pd.to_datetime(df.ts.min(), unit="s"), pd.to_datetime(df.ts.max(), unit="s"), flush=True)


def load_klines(out: str, sym: str) -> pd.DataFrame:
    d = os.path.join(out, "ref", "klines", sym)
    fs = sorted(os.listdir(d)) if os.path.isdir(d) else []
    if not fs:
        return pd.DataFrame(columns=["ts", "open", "high", "low", "close"])
    df = pd.concat([pd.read_parquet(os.path.join(d, f)) for f in fs], ignore_index=True)
    return df.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/srv/longshot-data/e2")
    ap.add_argument("--symbols", default="BTCUSDT,ETHUSDT,SOLUSDT,XRPUSDT")
    ap.add_argument("--start", default="2025-03-01")  # 3 months of warm-up history for vol models
    ap.add_argument("--end", default="2026-12-04")
    ap.add_argument("--what", default="dvol,klines")
    a = ap.parse_args()
    if "dvol" in a.what:
        pull_dvol(a.out, a.start, a.end)
    if "klines" in a.what:
        pull_klines(a.out, a.symbols.split(","), a.start, a.end)


if __name__ == "__main__":
    main()
