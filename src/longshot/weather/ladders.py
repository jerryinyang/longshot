"""E1: parse resolved daily highest-temperature ladders (events, bins, stations, resolution-rule family).

Run: python -m longshot.weather.ladders --out /srv/longshot-data/e1
Reads markets_raw.parquet -> events.parquet, bins.parquet, stations.parquet, exclusions.csv
"""
from __future__ import annotations

import argparse
import json
import os
import re

import numpy as np
import pandas as pd

# station -> (IANA tz, synoptic region). 10 regions; used for Tier-3 caps and time/macro bootstrap clusters.
STATIONS = {
    "KLGA": ("America/New_York", "NA_East"), "CYYZ": ("America/Toronto", "NA_East"),
    "KATL": ("America/New_York", "NA_East"), "KMIA": ("America/New_York", "NA_East"),
    "KORD": ("America/Chicago", "NA_Central"), "KDAL": ("America/Chicago", "NA_Central"),
    "KAUS": ("America/Chicago", "NA_Central"), "KHOU": ("America/Chicago", "NA_Central"),
    "KDEN": ("America/Denver", "NA_West"), "KBKF": ("America/Denver", "NA_West"),
    "KPHX": ("America/Phoenix", "NA_West"), "KLAX": ("America/Los_Angeles", "NA_West"),
    "KSFO": ("America/Los_Angeles", "NA_West"), "KSEA": ("America/Los_Angeles", "NA_West"),
    "MMMX": ("America/Mexico_City", "LatAm"), "MPMG": ("America/Panama", "LatAm"),
    "SBGR": ("America/Sao_Paulo", "LatAm"), "SAEZ": ("America/Argentina/Buenos_Aires", "LatAm"),
    "EGLC": ("Europe/London", "Europe_W"), "EHAM": ("Europe/Amsterdam", "Europe_W"),
    "LFPB": ("Europe/Paris", "Europe_W"), "LFPG": ("Europe/Paris", "Europe_W"),
    "LEMD": ("Europe/Madrid", "Europe_W"), "LIMC": ("Europe/Rome", "Europe_W"),
    "EDDM": ("Europe/Berlin", "Europe_W"),
    "EPWA": ("Europe/Warsaw", "Europe_E"), "EFHK": ("Europe/Helsinki", "Europe_E"),
    "UUWW": ("Europe/Moscow", "Europe_E"), "LTAC": ("Europe/Istanbul", "Europe_E"),
    "LTFM": ("Europe/Istanbul", "Europe_E"), "LLBG": ("Asia/Jerusalem", "Europe_E"),
    "OEJN": ("Asia/Riyadh", "MidEast_SAsia"), "OPKC": ("Asia/Karachi", "MidEast_SAsia"),
    "VILK": ("Asia/Kolkata", "MidEast_SAsia"),
    "ZBAA": ("Asia/Shanghai", "Asia_NE"), "ZSQD": ("Asia/Shanghai", "Asia_NE"),
    "ZSJN": ("Asia/Shanghai", "Asia_NE"), "ZHCC": ("Asia/Shanghai", "Asia_NE"),
    "RKSI": ("Asia/Seoul", "Asia_NE"), "RKPK": ("Asia/Seoul", "Asia_NE"), "RJTT": ("Asia/Tokyo", "Asia_NE"),
    "ZSPD": ("Asia/Shanghai", "China_CS"), "ZHHH": ("Asia/Shanghai", "China_CS"),
    "ZUUU": ("Asia/Shanghai", "China_CS"), "ZUCK": ("Asia/Shanghai", "China_CS"),
    "ZGGG": ("Asia/Shanghai", "China_CS"), "ZGSZ": ("Asia/Shanghai", "China_CS"),
    "RCSS": ("Asia/Taipei", "China_CS"), "RCTP": ("Asia/Taipei", "China_CS"),
    "WSSS": ("Asia/Singapore", "SEAsia"), "WMKK": ("Asia/Kuala_Lumpur", "SEAsia"),
    "RPLL": ("Asia/Manila", "SEAsia"), "WIHH": ("Asia/Jakarta", "SEAsia"),
    "NZWN": ("Pacific/Auckland", "South"), "FACT": ("Africa/Johannesburg", "South"),
    "DNMM": ("Africa/Lagos", "South"),
}

MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                          "september", "october", "november", "december"])}
NUM = r"(-?\d+)"


def parse_bin(title: str):
    """group_item_title -> (lo, hi, unit) inclusive whole-degree bounds; tails use -inf/+inf.

    '9°C' -> (9, 9); '84-85°F' -> (84, 85); '4°C or below' -> (-inf, 4); '98°F or higher' -> (98, inf);
    '-5°C' -> (-5, -5); '-3--2°F' / '-3–-2°F' ranges with negatives are handled.
    """
    if not title:
        return None
    t = title.replace("−", "-").replace(" ", "")
    u = "F" if "°F" in t else ("C" if "°C" in t else None)
    if u is None:
        return None
    body = t.split("°")[0]
    tail = t.split("°")[1][1:].lower()
    if tail.startswith("orbelow") or tail.startswith("orlower"):
        return (-np.inf, float(body), u)
    if tail.startswith("orhigher") or tail.startswith("orabove"):
        return (float(body), np.inf, u)
    m = re.fullmatch(NUM + r"[-–]" + NUM, body)
    if m:
        return (float(m.group(1)), float(m.group(2)), u)
    m = re.fullmatch(NUM, body)
    if m:
        return (float(m.group(1)), float(m.group(1)), u)
    return None


def rule_family(desc: str) -> str:
    d = desc or ""
    if "hourly temperature remark" in d:
        return "metar"   # routine METAR only, T-group tenths (body fallback), round-half-up (from 2026-10-23)
    if "weather.gov" in d:
        return "noaa"    # NOAA/NWS timeseries page, whole degrees
    if "wunderground" in d.lower():
        return "wu"      # Weather Underground daily history, whole degrees
    return "other"


def station_of(res_src, desc) -> str | None:
    s = f"{res_src} {desc}"
    for pat in (r"ids=([A-Za-z]{4})", r"site=([A-Za-z]{4})", r"/([A-Z]{4})(?:[/\s\.\?]|$)", r"\(([A-Z]{4})\)"):
        x = re.search(pat, s)
        if x:
            return x.group(1).upper()
    return None


def obs_date(slug: str, title: str, end_date: str):
    """Local observation date parsed from the event slug/title ('...-on-december-3-2026'); year from endDate."""
    end = pd.Timestamp(end_date).tz_localize(None)
    m = re.search(r"on-([a-z]+)-(\d{1,2})(?:-(\d{4}))?", slug or "") or \
        re.search(r"on ([A-Za-z]+) (\d{1,2})", title or "")
    if not m or m.group(1).lower() not in MONTHS:
        return None
    mo, d = MONTHS[m.group(1).lower()], int(m.group(2))
    for y in (end.year, end.year - 1, end.year + 1):
        try:
            dt = pd.Timestamp(year=y, month=mo, day=d)
        except ValueError:
            continue
        if abs((dt - end.normalize()).days) <= 3:
            return dt.date()
    return None


def build(out: str):
    m = pd.read_parquet(os.path.join(out, "markets_raw.parquet"))
    m = m[m.series_slug.fillna("").str.endswith("daily-weather")].copy()
    excl = []
    ev = m.drop_duplicates("event_id")[["event_id", "event_slug", "event_title", "series_slug", "description",
                                         "resolution_source", "end_date"]].copy()
    ev["city"] = ev.series_slug.str.replace("-daily-weather", "")
    ev["fam"] = ev.description.map(rule_family)
    ev["icao"] = [station_of(a, b) for a, b in zip(ev.resolution_source, ev.description)]
    ev["date"] = [obs_date(a, b, c) for a, b, c in zip(ev.event_slug, ev.event_title, ev.end_date)]
    b = m[["market_id", "condition_id", "event_id", "token_yes", "token_no", "group_item_title", "outcome_prices",
           "volume", "fee_rate", "fees_enabled", "closed_time", "tick"]].copy()
    pb = b.group_item_title.map(parse_bin)
    b["lo"] = [x[0] if x else np.nan for x in pb]
    b["hi"] = [x[1] if x else np.nan for x in pb]
    b["unit"] = [x[2] if x else None for x in pb]
    op = b.outcome_prices.map(json.loads)
    b["y"] = [1 if (len(x) == 2 and x[0] == "1") else (0 if (len(x) == 2 and x[1] == "1") else -1) for x in op]
    g = b.groupby("event_id")
    q = pd.DataFrame(dict(n_bins=g.size(), n_bad=g.lo.apply(lambda s: s.isna().sum()), n_win=g.y.apply(lambda s: (s == 1).sum()),
                          n_unres=g.y.apply(lambda s: (s == -1).sum()), units=g.unit.nunique(),
                          unit=g.unit.first(), ladder_volume=g.volume.sum()))

    def contiguous(d):
        d = d.sort_values("lo")
        lo, hi = d.lo.to_numpy(), d.hi.to_numpy()
        return bool(len(d) >= 3 and np.isneginf(lo[0]) and np.isposinf(hi[-1]) and np.all(lo[1:] == hi[:-1] + 1))
    q["contig"] = g.apply(contiguous)
    ev = ev.join(q, on="event_id")
    reasons = [("no_station_or_unmapped", ev.icao.isna() | ~ev.icao.isin(STATIONS)), ("rule_other", ev.fam == "other"),
               ("no_date", ev.date.isna()), ("bin_parse", ev.n_bad > 0), ("not_one_winner", (ev.n_win != 1) | (ev.n_unres > 0)),
               ("not_contiguous_partition", ~ev.contig.fillna(False))]
    ev["excl"] = ""
    for name, mask in reasons:
        ev.loc[mask & (ev.excl == ""), "excl"] = name
    ex = ev[ev.excl != ""].groupby(["excl", "city"]).size().rename("n").reset_index()
    ok = ev[ev.excl == ""].copy()
    ok["tz"] = ok.icao.map(lambda s: STATIONS[s][0])
    ok["region"] = ok.icao.map(lambda s: STATIONS[s][1])
    # ex-ante clocks (UTC): local observation day [day_start, day_end)
    ds = [pd.Timestamp(d).tz_localize(tz).tz_convert("UTC") for d, tz in zip(ok.date, ok.tz)]
    de = [(pd.Timestamp(d) + pd.Timedelta(days=1)).tz_localize(tz).tz_convert("UTC") for d, tz in zip(ok.date, ok.tz)]
    ok["day_start"] = pd.to_datetime(ds, utc=True)
    ok["day_end"] = pd.to_datetime(de, utc=True)
    ok["event"] = ok.city + "|" + ok.date.astype(str)
    ok = ok.drop(columns=["description", "resolution_source"])
    ok["date"] = ok.date.astype(str)
    b = b[b.event_id.isin(ok.event_id)].copy()
    b["bin_order"] = b.groupby("event_id").lo.rank(method="first").astype(int) - 1
    ok.to_parquet(os.path.join(out, "events.parquet"))
    b.to_parquet(os.path.join(out, "bins.parquet"))
    ex.to_csv(os.path.join(out, "exclusions.csv"), index=False)
    st = pd.DataFrame([dict(icao=k, tz=v[0], region=v[1]) for k, v in STATIONS.items() if k in set(ok.icao)])
    try:
        from ..recorder.external import station_info
        info = station_info(sorted(st.icao))
        st["lat"] = st.icao.map(lambda s: (info.get(s) or {}).get("lat"))
        st["lon"] = st.icao.map(lambda s: (info.get(s) or {}).get("lon"))
    except Exception as e:  # pragma: no cover
        print("station_info failed", e)
    st.to_parquet(os.path.join(out, "stations.parquet"))
    print("events ok", len(ok), "bins", len(b), "excluded", int(ex.n.sum()))
    print(ex.groupby("excl").n.sum().to_string())
    print(ok.groupby("fam").size().to_dict(), ok.unit.value_counts().to_dict())
    print(st[st.lat.isna()] if "lat" in st else "no latlon")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/srv/longshot-data/e1")
    build(ap.parse_args().out)
