"""External fair-value input snapshots, timestamp-aligned with the book recorder (all public, read-only).

Sleeve A : METAR observations (aviationweather.gov) + NWP ensembles (Open-Meteo ensemble API: ECMWF IFS, GEFS, ICON)
Sleeve B : Deribit index / DVOL / option mark-IV surface + Binance spot
Sleeve C1: sharp sportsbook odds via The Odds API (Pinnacle + Betfair Exchange) — only if ODDS_API_KEY is set
"""
from __future__ import annotations

import os
import time

from ..http import get_json

AWC = "https://aviationweather.gov/api/data"
OPEN_METEO_ENS = "https://ensemble-api.open-meteo.com/v1/ensemble"
OPEN_METEO_FC = "https://api.open-meteo.com/v1/forecast"
DERIBIT = "https://www.deribit.com/api/v2/public"
BINANCE = "https://api.binance.com/api/v3"
ODDS_API = "https://api.the-odds-api.com/v4"

ENS_MODELS = ["ecmwf_ifs025", "gfs025", "icon_seamless"]
DET_MODELS = ["ecmwf_ifs025", "gfs_seamless", "icon_seamless", "ncep_nbm_conus", "ncep_hrrr_conus"]
SPOT_SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "BNBUSDT", "HYPEUSDT", "LINKUSDT",
                "ADAUSDT", "SUIUSDT", "AVAXUSDT", "LTCUSDT"]


def station_info(icaos: list[str]) -> dict[str, dict]:
    out = {}
    for i in range(0, len(icaos), 50):
        js = get_json(AWC + "/stationinfo", {"ids": ",".join(icaos[i:i + 50]), "format": "json"}, timeout=40) or []
        for s in js:
            out[s.get("icaoId")] = dict(icao=s.get("icaoId"), lat=s.get("lat"), lon=s.get("lon"),
                                        elev=s.get("elev"), name=s.get("site"), country=s.get("country"))
    return out


def metar(icaos: list[str], hours: int = 2) -> list[dict]:
    """Latest raw METAR/SPECI reports for the stations. Raw text is kept verbatim (T-group remarks matter)."""
    t = int(time.time() * 1000)
    rows = []
    for i in range(0, len(icaos), 50):
        js = get_json(AWC + "/metar", {"ids": ",".join(icaos[i:i + 50]), "format": "json", "hours": hours},
                      timeout=40) or []
        for r in js:
            rows.append(dict(t=t, icao=r.get("icaoId"), obs=r.get("obsTime"), rcpt=r.get("receiptTime"),
                             type=r.get("metarType"), temp=r.get("temp"), dewp=r.get("dewp"), raw=r.get("rawOb")))
    return rows


def ensembles(stations: dict[str, dict], forecast_days: int = 4) -> list[dict]:
    """Per-station hourly 2m-temperature ensemble members (raw API payload kept, one row per station x model)."""
    t = int(time.time() * 1000)
    rows = []
    for icao, s in stations.items():
        if s.get("lat") is None:
            continue
        for model in ENS_MODELS:
            try:
                j = get_json(OPEN_METEO_ENS, {"latitude": s["lat"], "longitude": s["lon"], "hourly": "temperature_2m",
                                              "models": model, "forecast_days": forecast_days, "timezone": "UTC"},
                             tries=3, timeout=40)
            except Exception as e:  # one model/station failing must not sink the snapshot
                rows.append(dict(t=t, icao=icao, model=model, kind="ens", err=str(e)[:160]))
                continue
            h = j.get("hourly") or {}
            members = {k: v for k, v in h.items() if k.startswith("temperature_2m")}
            rows.append(dict(t=t, icao=icao, model=model, kind="ens", time=h.get("time"), members=members,
                             elevation=j.get("elevation")))
            time.sleep(0.15)
        try:
            j = get_json(OPEN_METEO_FC, {"latitude": s["lat"], "longitude": s["lon"], "hourly": "temperature_2m",
                                         "models": ",".join(DET_MODELS), "forecast_days": forecast_days,
                                         "timezone": "UTC"}, tries=3, timeout=40)
            h = j.get("hourly") or {}
            rows.append(dict(t=t, icao=icao, model="deterministic", kind="det", time=h.get("time"),
                             members={k: v for k, v in h.items() if k.startswith("temperature_2m")}))
        except Exception as e:
            rows.append(dict(t=t, icao=icao, model="deterministic", kind="det", err=str(e)[:160]))
        time.sleep(0.15)
    return rows


def spot() -> list[dict]:
    t = int(time.time() * 1000)
    js = get_json(BINANCE + "/ticker/bookTicker", timeout=15)
    want = set(SPOT_SYMBOLS)
    return [dict(t=t, src="binance", sym=r["symbol"], bid=float(r["bidPrice"]), ask=float(r["askPrice"]))
            for r in js if r.get("symbol") in want]


def deribit_surface() -> list[dict]:
    """Index, DVOL and the full option mark-IV surface (trimmed fields) for BTC/ETH + USDC-settled alts."""
    t = int(time.time() * 1000)
    rows = []
    for idx in ("btc_usd", "eth_usd", "sol_usd", "xrp_usd"):
        try:
            r = get_json(DERIBIT + "/get_index_price", {"index_name": idx}, tries=3, timeout=15)["result"]
            rows.append(dict(t=t, kind="index", name=idx, px=r.get("index_price")))
        except Exception as e:
            rows.append(dict(t=t, kind="index", name=idx, err=str(e)[:120]))
    for cur in ("BTC", "ETH"):
        try:
            now = int(time.time() * 1000)
            r = get_json(DERIBIT + "/get_volatility_index_data",
                         {"currency": cur, "start_timestamp": now - 3600_000, "end_timestamp": now, "resolution": "60"},
                         tries=3, timeout=15)["result"]["data"]
            if r:
                rows.append(dict(t=t, kind="dvol", name=cur, ts=r[-1][0], close=r[-1][4]))
        except Exception as e:
            rows.append(dict(t=t, kind="dvol", name=cur, err=str(e)[:120]))
    for cur in ("BTC", "ETH", "USDC"):
        try:
            r = get_json(DERIBIT + "/get_book_summary_by_currency", {"currency": cur, "kind": "option"},
                         tries=3, timeout=30)["result"]
        except Exception as e:
            rows.append(dict(t=t, kind="opt", cur=cur, err=str(e)[:120]))
            continue
        for o in r:
            if o.get("mark_iv") is None:
                continue
            rows.append(dict(t=t, kind="opt", i=o.get("instrument_name"), iv=o.get("mark_iv"),
                             u=o.get("underlying_price"), mp=o.get("mark_price"), b=o.get("bid_price"),
                             a=o.get("ask_price"), oi=o.get("open_interest")))
    return rows


def sharp_odds(sport_keys: list[str] | None = None) -> list[dict]:
    """Pinnacle / Betfair-Exchange h2h odds via The Odds API. Returns [] when ODDS_API_KEY is absent."""
    key = os.environ.get("ODDS_API_KEY")
    if not key:
        return []
    t = int(time.time() * 1000)
    rows = []
    if sport_keys is None:
        sport_keys = [s["key"] for s in get_json(ODDS_API + "/sports", {"apiKey": key}, tries=2) if s.get("active")
                      and not s.get("has_outrights")]
    for sk in sport_keys:
        try:
            js = get_json(ODDS_API + f"/sports/{sk}/odds",
                          {"apiKey": key, "regions": "eu", "markets": "h2h", "oddsFormat": "decimal",
                           "bookmakers": "pinnacle,betfair_ex_eu"}, tries=2, timeout=30)
        except Exception as e:
            rows.append(dict(t=t, sport=sk, err=str(e)[:120]))
            continue
        for ev in js:
            rows.append(dict(t=t, sport=sk, id=ev.get("id"), start=ev.get("commence_time"), home=ev.get("home_team"),
                             away=ev.get("away_team"), books=ev.get("bookmakers")))
    return rows
