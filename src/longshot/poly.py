"""Read-only Polymarket public API helpers (Gamma metadata, CLOB books, Data API v2 trades/prices).

No authenticated endpoints, no order routes. Nothing in this package can place or sign an order.
"""
from __future__ import annotations

import json

from .http import get_json, post_json

GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
DATA = "https://data-api.polymarket.com/v2"


def jl(x):
    """Gamma returns some list fields as JSON-encoded strings."""
    if isinstance(x, str):
        try:
            return json.loads(x)
        except ValueError:
            return []
    return x or []


def gamma_events(params: dict, max_pages: int = 200, page: int = 100):
    """Walk Gamma /events/keyset (cursor pagination). Yields raw event dicts with nested markets."""
    cur, pages = None, 0
    while pages < max_pages:
        p = {"limit": page, **params}
        if cur:
            p["after_cursor"] = cur
        j = get_json(GAMMA + "/events/keyset", p)
        evs = j.get("events") or []
        yield from evs
        cur = j.get("next_cursor")
        pages += 1
        if not cur or not evs:
            return


def gamma_markets(params: dict, max_pages: int = 2000, page: int = 100):
    """Walk Gamma /markets/keyset. Yields raw market dicts."""
    cur, pages = None, 0
    while pages < max_pages:
        p = {"limit": page, **params}
        if cur:
            p["after_cursor"] = cur
        j = get_json(GAMMA + "/markets/keyset", p)
        ms = j.get("markets") or []
        yield from ms
        cur = j.get("next_cursor")
        pages += 1
        if not cur or not ms:
            return


def market_row(m: dict, ev: dict | None = None) -> dict:
    """Flatten a Gamma market (+ parent event) into the fields Phase 5 needs."""
    ev = ev or (m.get("events") or [{}])[0]
    toks = jl(m.get("clobTokenIds"))
    tags = [t.get("slug") for t in (m.get("tags") or ev.get("tags") or []) if t.get("slug")]
    fs = m.get("feeSchedule") or {}
    series = ev.get("seriesSlug") or ((ev.get("series") or [{}])[0].get("slug") if ev.get("series") else None)
    return dict(
        market_id=str(m.get("id")), condition_id=m.get("conditionId"), question=m.get("question"),
        slug=m.get("slug"), outcomes=json.dumps(jl(m.get("outcomes"))),
        outcome_prices=json.dumps(jl(m.get("outcomePrices"))),
        token_yes=toks[0] if len(toks) > 0 else None, token_no=toks[1] if len(toks) > 1 else None,
        volume=float(m.get("volumeNum") or m.get("volume") or 0),
        liquidity=float(m.get("liquidityNum") or m.get("liquidity") or 0),
        start_date=m.get("startDate"), end_date=m.get("endDate"), created_at=m.get("createdAt"),
        closed_time=m.get("closedTime"), closed=bool(m.get("closed")), active=bool(m.get("active")),
        accepting_orders=bool(m.get("acceptingOrders")),
        neg_risk=bool(m.get("negRisk")), uma_statuses=json.dumps(m.get("umaResolutionStatuses")),
        fee_type=m.get("feeType"), fees_enabled=bool(m.get("feesEnabled")),
        fee_rate=float(fs.get("rate") or 0) if isinstance(fs, dict) else 0.0,
        fee_schedule=json.dumps(fs), tick=float(m.get("orderPriceMinTickSize") or 0.01),
        min_size=float(m.get("orderMinSize") or 0),
        sports_type=m.get("sportsMarketType"), game_start=m.get("gameStartTime"),
        group_item_title=m.get("groupItemTitle"), group_item_threshold=m.get("groupItemThreshold"),
        best_bid=m.get("bestBid"), best_ask=m.get("bestAsk"), last_trade=m.get("lastTradePrice"),
        day_change=m.get("oneDayPriceChange"), description=m.get("description"),
        resolution_source=m.get("resolutionSource"),
        tags="|".join(tags), event_id=str(ev.get("id")) if ev.get("id") is not None else None,
        event_slug=ev.get("slug"), event_title=ev.get("title"), event_neg_risk=bool(ev.get("negRisk")),
        series_slug=series, event_end_date=ev.get("endDate"),
    )


def books(token_ids: list[str], batch: int = 100) -> list[dict]:
    """POST /books for many tokens. Returns raw book dicts (bids/asks as [{price,size}], timestamp, hash...)."""
    out = []
    for i in range(0, len(token_ids), batch):
        chunk = token_ids[i:i + batch]
        out.extend(post_json(CLOB + "/books", [{"token_id": t} for t in chunk], tries=4, timeout=20) or [])
    return out


def data_walk(route: str, params: dict, max_pages: int | None = None):
    """Cursor-walk a Data API v2 list route. Yields (rows, truncated)."""
    p, pages = dict(params), 0
    while True:
        j = get_json(DATA + route, p)
        rows = j.get("data") or []
        cur = (j.get("pagination") or {}).get("next_cursor")
        pages += 1
        trunc = bool(cur) and max_pages is not None and pages >= max_pages
        yield rows, trunc
        if not cur or trunc:
            return
        p = dict(params)
        p["cursor"] = cur
