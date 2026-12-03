"""Track A recorder extension (plan_v2_pivot §3 rule 10): live 80c-99.5c favorite books + UMA resolution latency.

Pure selection / state logic (no I/O) so it is unit-testable. READ-ONLY like the rest of the recorder.

Design points that protect against Cycle 1 regressions:
  * Admission is OUTCOME-BLIND: a market enters when one outcome is priced in [lo, hi] and the book accepts orders.
  * Tracking is STICKY: once admitted, the favorite-side token keeps being recorded until the market is resolved,
    even if its price collapses out of the band. Dropping collapsed favorites would censor exactly the left tail.
  * Resolution latency is logged from wall-clock observation of Gamma lifecycle changes (uma status proposed /
    disputed / resolved, closed flag, closedTime) next to the ex-ante scheduled endDate, so the pre-endDate hold
    and the post-endDate settlement lag can be separated.
"""
from __future__ import annotations

import json

from .. import poly

CAT_RULES = [("crypto_updown", {"up-or-down"}), ("esports", {"esports"}), ("sports", {"sports"}),
             ("weather", {"weather"}), ("geopolitics", {"geopolitics"}),
             ("elections", {"elections", "global-elections", "us-presidential-election"}),
             ("politics", {"politics"}), ("crypto_other", {"crypto", "crypto-prices"}),
             ("finance_econ", {"finance", "economy", "equities", "stocks", "business", "fed", "economics"}),
             ("tech", {"tech", "ai"}),
             ("culture", {"pop-culture", "culture", "tweets-markets", "mentions", "movies", "music", "awards"})]


def categorize(tags) -> str:
    """Same first-match rule as research run 85ea4c0040 (scripts/04_sample.py) so live and historical strata align."""
    s = set(tags.split("|")) if isinstance(tags, str) else set(tags or [])
    for name, keys in CAT_RULES:
        if s & keys:
            return name
    return "other"


def _prices(m: dict) -> list[float]:
    try:
        return [float(x) for x in poly.jl(m.get("outcomePrices"))]
    except (TypeError, ValueError):
        return []


def candidates(markets, lo: float = 0.80, hi: float = 0.995, now: float | None = None,
               soon_days: float = 14.0) -> list[dict]:
    """Outcome-blind favorite candidates, ordered round-robin across categories; within a category, markets whose
    SCHEDULED end (ex-ante endDate) falls within `soon_days` come first (they yield resolution-latency
    observations inside the shadow window), then descending Gamma liquidity."""
    from .universe import _ts
    by_cat: dict[str, list] = {}
    for m in markets:
        toks = poly.jl(m.get("clobTokenIds"))
        if m.get("closed") or not m.get("active", True) or not m.get("enableOrderBook", True) or len(toks) != 2:
            continue
        if not m.get("acceptingOrders"):
            continue
        px = _prices(m)
        if len(px) != 2:
            continue
        fi = 0 if px[0] >= px[1] else 1
        if not (lo <= px[fi] <= hi):
            continue
        ev = (m.get("events") or [{}])[0]
        r = poly.market_row(m, ev)
        r.pop("description", None)
        r.update(sleeve="favorites", fast=False, fav_index=fi, fav_price=px[fi], token_rec=toks[fi],
                 cat=categorize(r["tags"]), uma_bond=m.get("umaBond"), custom_liveness=m.get("customLiveness"),
                 holding_rewards=bool(m.get("holdingRewardsEnabled")), combo_status=m.get("comboStatus"),
                 resolved_by=m.get("resolvedBy"))
        end = _ts(m.get("endDate"))
        r["soon"] = bool(now is not None and end is not None and now - 2 * 86400 <= end <= now + soon_days * 86400)
        by_cat.setdefault(r["cat"], []).append(r)
    for v in by_cat.values():
        v.sort(key=lambda r: (not r["soon"], -r["liquidity"]))
    out, k = [], 0
    cats = sorted(by_cat)
    while True:
        layer = [by_cat[c][k] for c in cats if k < len(by_cat[c])]
        if not layer:
            return out
        out += sorted(layer, key=lambda r: (not r["soon"], -r["liquidity"]))
        k += 1


def admit(sticky: dict, cands: list[dict], cap: int, now: float) -> list[dict]:
    """Fill free slots of the sticky tracked set from `cands` (priority order). Returns newly admitted rows.

    Never evicts: a tracked market leaves only when the resolution tracker deletes it after it is resolved."""
    new = []
    for r in cands:
        if len(sticky) >= cap:
            break
        if r["market_id"] in sticky:
            continue
        r = dict(r, admit_t=now)
        sticky[r["market_id"]] = r
        new.append(r)
    return new


def res_state(m: dict) -> dict:
    """Lifecycle state of a Gamma market; price drift of an open market is deliberately NOT part of the state."""
    closed = bool(m.get("closed"))
    st = poly.jl(m.get("umaResolutionStatuses"))
    px = _prices(m) if closed else []
    win = None
    if closed and len(px) == 2 and sorted(px) == [0.0, 1.0]:
        win = 0 if px[0] == 1.0 else 1
    return dict(closed=closed, uma=list(st), accepting=bool(m.get("acceptingOrders")), closed_time=m.get("closedTime"),
                uma_end=m.get("umaEndDate"), winner_index=win, final_prices=px if closed else None)


def res_row(m: dict, state: dict, tracked: dict, t_ms: int) -> dict:
    fi = tracked.get("fav_index")
    won = None if state["winner_index"] is None or fi is None else bool(state["winner_index"] == fi)
    return dict(t=t_ms, market_id=str(m.get("id")), condition_id=m.get("conditionId"), end_date=m.get("endDate"),
                game_start=m.get("gameStartTime"), neg_risk=bool(m.get("negRisk")),
                auto_resolved=m.get("automaticallyResolved"), resolved_by=m.get("resolvedBy"),
                updated_at=m.get("updatedAt"), best_bid=m.get("bestBid"), best_ask=m.get("bestAsk"),
                last_trade=m.get("lastTradePrice"), open_prices=None if state["closed"] else _prices(m),
                fav_index=fi, fav_price_admit=tracked.get("fav_price"), admit_t=tracked.get("admit_t"),
                fav_won=won, **state)


def dumps_state(s: dict) -> str:
    return json.dumps(s, sort_keys=True)
