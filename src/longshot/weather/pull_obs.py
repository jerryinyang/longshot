"""E1 step 2/3 pulls: IEM ASOS raw METAR archive and Open-Meteo Previous-Runs forecasts, per station.

Run: python -m longshot.weather.pull_obs --what metar|forecast --out /srv/longshot-data/e1
Stations come from {out}/stations.parquet (icao, lat, lon, tz). Resumable (one parquet per station).
"""
from __future__ import annotations

import argparse
import io
import os
import re
import time

import numpy as np
import pandas as pd

from ..http import get_json, get_text

IEM = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
PREV = "https://previous-runs-api.open-meteo.com/v1/forecast"
MODELS = ["gfs_seamless", "ecmwf_ifs025", "icon_seamless"]
LEADS = [1, 2, 3]
TG = re.compile(r"\bT([01])(\d{3})([01])(\d{3})\b")
BODY = re.compile(r"\s(M?\d{2})/(M?\d{2})?\s")


def parse_temp(raw: str):
    """Return (temp_c_tenths_from_T_group or nan, temp_c_whole_from_body or nan)."""
    t10 = np.nan
    m = TG.search(raw or "")
    if m:
        t10 = (-1 if m.group(1) == "1" else 1) * int(m.group(2)) / 10.0
    tb = np.nan
    m = BODY.search(" " + (raw or "") + " ")
    if m:
        s = m.group(1)
        tb = -float(s[1:]) if s.startswith("M") else float(s)
    return t10, tb


def iem_id(icao: str) -> str:
    return icao[1:] if icao.startswith("K") and len(icao) == 4 else icao


def pull_metar(icao: str, start: str, end: str) -> pd.DataFrame:
    s, e = pd.Timestamp(start), pd.Timestamp(end)
    frames = []
    for rt, label in ((3, "METAR"), (4, "SPECI")):
        txt = get_text(IEM, [("station", iem_id(icao)), ("data", "metar"), ("year1", s.year), ("month1", s.month),
                             ("day1", s.day), ("year2", e.year), ("month2", e.month), ("day2", e.day),
                             ("tz", "Etc/UTC"), ("format", "onlycomma"), ("report_type", rt)], timeout=300)
        time.sleep(6)
        if not txt.startswith("station"):
            raise RuntimeError(f"IEM {icao}: {txt[:120]}")
        d = pd.read_csv(io.StringIO(txt), usecols=[0, 1, 2], names=["station", "valid", "metar"], skiprows=1,
                        on_bad_lines="skip")
        d["rtype"] = label
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    d["valid"] = pd.to_datetime(d["valid"], utc=True, errors="coerce")
    d = d.dropna(subset=["valid"])
    tt = d["metar"].map(parse_temp)
    d["t10"] = [x[0] for x in tt]
    d["tb"] = [x[1] for x in tt]
    d["icao"] = icao
    return d.sort_values("valid").drop_duplicates(["valid", "metar"])[["icao", "valid", "rtype", "t10", "tb", "metar"]]


def pull_forecast(icao: str, lat: float, lon: float, start: str, end: str) -> pd.DataFrame:
    """Hourly 2m temperature (°C) as forecast 1/2/3 days before valid time, per model. Chunked by ~3 months."""
    hv = ",".join(f"temperature_2m_previous_day{k}" for k in LEADS)
    frames = []
    for a in pd.date_range(start, end, freq="90D"):
        b = min(a + pd.Timedelta(days=89), pd.Timestamp(end))
        j = get_json(PREV, {"latitude": lat, "longitude": lon, "hourly": hv, "models": ",".join(MODELS),
                            "start_date": a.strftime("%Y-%m-%d"), "end_date": b.strftime("%Y-%m-%d"),
                            "timezone": "UTC"}, timeout=120)
        h = j["hourly"]
        d = pd.DataFrame({"valid": pd.to_datetime(h["time"], utc=True)})
        for k in LEADS:
            for m in MODELS:
                d[f"{m}_d{k}"] = pd.to_numeric(pd.Series(h.get(f"temperature_2m_previous_day{k}_{m}")), errors="coerce").astype("float32")
        frames.append(d)
        time.sleep(1.0)
    d = pd.concat(frames, ignore_index=True)
    d["icao"] = icao
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--what", required=True, choices=["metar", "forecast"])
    ap.add_argument("--out", default="/srv/longshot-data/e1")
    ap.add_argument("--start", default="2025-05-01")
    ap.add_argument("--end", default="2026-12-03")
    a = ap.parse_args()
    st = pd.read_parquet(os.path.join(a.out, "stations.parquet"))
    od = os.path.join(a.out, a.what)
    os.makedirs(od, exist_ok=True)
    for r in st.itertuples():
        p = os.path.join(od, r.icao + ".parquet")
        if os.path.exists(p):
            continue
        try:
            d = pull_metar(r.icao, a.start, a.end) if a.what == "metar" else pull_forecast(r.icao, r.lat, r.lon, a.start, a.end)
            d.to_parquet(p + ".tmp")
            os.replace(p + ".tmp", p)
            print(r.icao, len(d), flush=True)
        except Exception as ex:
            print("ERR", r.icao, str(ex)[:200], flush=True)
            time.sleep(20)
