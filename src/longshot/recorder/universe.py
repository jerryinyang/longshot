"""Live target-universe discovery for the recorder (Gamma API, read-only).

Sleeves:
  weather   — Sleeve A : daily temperature NegRisk ladders (all bins of every open city-date)
  crypto    — Sleeve B : binary crypto price targets (TOUCH hit-price / TERMINAL multi-strikes); no up-or-down
  sports    — Sleeve C1: binary moneylines, game start within 7d, long-shot side in a wide 8c-32c window
  deadline  — Sleeve C2: non-recurring binaries with scheduled endDate within 72h and a cheap side (1c-30c)

The recorder deliberately records a superset of each sleeve's tradable band; the strict Phase 4 gates
(price band, depth, volume, horizon) are applied at analysis time on recorded books, never here.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timedelta, timezone

from .. import poly

INTRADAY = re.compile(r"(up-or-down|updown|-5m|-15m|-1h|hourly|-4h)", re.I)
ICAO = re.compile(r"\(([A-Z]{4})\)")


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _ts(s: str | None) -> float | None:
    if not s:
        return None
    s = s.strip().replace(" ", "T")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    elif re.search(r"[+-]\d\d$", s):  # Gamma gameStartTime: "2026-01-16 13:00:00+00"
        s += ":00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def _prices(m: dict) -> list[float]:
    try:
        return [float(x) for x in poly.jl(m.get("outcomePrices"))]
    except (TypeError, ValueError):
        return []


def _tradable(m: dict) -> bool:
    return (not m.get("closed")) and m.get("active", True) and m.get("enableOrderBook", True) \
        and len(poly.jl(m.get("clobTokenIds"))) == 2


def _row(m: dict, ev: dict, sleeve: str, **extra) -> dict:
    r = poly.market_row(m, ev)
    r.pop("description", None)
    r["sleeve"] = sleeve
    r.update(extra)
    return r


def weather(now: float) -> list[dict]:
    out = []
    for ev in poly.gamma_events({"closed": "false", "tag_slug": "weather"}, max_pages=30):
        tags = {t.get("slug") for t in ev.get("tags") or []}
        series = ev.get("seriesSlug") or ""
        if not ("daily-temperature" in tags or "daily-weather" in series or "temperature" in series):
            continue
        ms = [m for m in ev.get("markets") or [] if _tradable(m)]
        if not ms:
            continue
        desc = (ms[0].get("description") or ev.get("description") or "")
        st = ICAO.search(desc)
        end = _ts(ev.get("endDate"))
        # local observation day in progress for any timezone: endDate(12Z of the date) -12h .. +18h
        fast = end is not None and (end - 12 * 3600) <= now <= (end + 18 * 3600)
        for m in ms:
            out.append(_row(m, ev, "weather", station=st.group(1) if st else None, fast=fast))
    return out


def crypto(now: float) -> list[dict]:
    out, seen = [], set()
    horizon = now + 35 * 86400
    for tag in ("hit-price", "multi-strikes"):
        for ev in poly.gamma_events({"closed": "false", "tag_slug": tag}, max_pages=30):
            tags = {t.get("slug") for t in ev.get("tags") or []}
            series = ev.get("seriesSlug") or ""
            if not ({"crypto", "crypto-prices"} & tags):
                continue  # equities / commodities strikes are out of scope for Sleeve B
            if INTRADAY.search(series) or INTRADAY.search(ev.get("slug") or "") or "up-or-down" in tags:
                continue
            for m in ev.get("markets") or []:
                end = _ts(m.get("endDate"))
                if not _tradable(m) or m.get("negRisk") or end is None or end > horizon or m["id"] in seen:
                    continue
                seen.add(m["id"])
                out.append(_row(m, ev, "crypto", payoff="TOUCH" if tag == "hit-price" else "TERMINAL", fast=False))
    return out


def sports(now: float, cap: int = 600, lo: float = 0.08, hi: float = 0.32, min_liq: float = 500.0) -> list[dict]:
    cand = []
    for m in poly.gamma_markets({"closed": "false", "sports_market_types": "moneyline", "include_tag": "true"},
                                max_pages=120):
        if not _tradable(m) or m.get("negRisk"):
            continue
        gs = _ts(m.get("gameStartTime"))
        if gs is None or not (now - 4 * 3600 <= gs <= now + 7 * 86400):
            continue
        px = _prices(m)
        if len(px) != 2 or not (lo <= min(px) <= hi):
            continue
        liq = float(m.get("liquidityNum") or 0)
        if liq < min_liq:
            continue
        cand.append((liq, m))
    cand.sort(key=lambda x: -x[0])
    return [_row(m, (m.get("events") or [{}])[0], "sports", fast=False) for _, m in cand[:cap]]


EXCLUDE_DEADLINE_TAGS = {"weather", "crypto-prices", "sports", "esports", "recurring", "up-or-down"}


def deadline(now: float, cap: int = 400, lo: float = 0.01, hi: float = 0.30, min_vol: float = 5000.0) -> list[dict]:
    t = datetime.fromtimestamp(now, timezone.utc)
    cand = []
    for m in poly.gamma_markets({"closed": "false", "include_tag": "true", "volume_num_min": min_vol,
                                 "end_date_min": _iso(t), "end_date_max": _iso(t + timedelta(hours=72))},
                                max_pages=60):
        if not _tradable(m) or m.get("negRisk"):
            continue
        tags = {x.get("slug") for x in m.get("tags") or []}
        if tags & EXCLUDE_DEADLINE_TAGS or m.get("sportsMarketType"):
            continue
        px = _prices(m)
        if len(px) != 2 or not (lo <= min(px) <= hi):
            continue
        cand.append((float(m.get("volumeNum") or 0), m))
    cand.sort(key=lambda x: -x[0])
    return [_row(m, (m.get("events") or [{}])[0], "deadline", fast=False) for _, m in cand[:cap]]


BUILDERS = {"weather": weather, "crypto": crypto, "sports": sports, "deadline": deadline}


def build(sleeves=("weather", "crypto", "sports", "deadline"), now: float | None = None) -> dict[str, list[dict]]:
    now = now or time.time()
    return {s: BUILDERS[s](now) for s in sleeves}
