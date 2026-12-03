"""Parse Polymarket crypto price-target markets into TOUCH / TERMINAL barrier contracts.

TOUCH    : "Will Bitcoin reach / dip to $K <range>?"  -> YES iff any Binance 1m candle High >= K (up)
           or Low <= K (down) inside the ET date range.
TERMINAL : "Will the price of Bitcoin be above $K on <date>?" -> YES iff the Binance 1m candle at the
           fixing time (noon ET; == scheduled endDate) has Close > K ("below"/"less than": Close < K).
Everything else (up-or-down, intraday recurrences, NegRisk "between" brackets, non-price crypto markets,
non-Binance sources) is excluded with an explicit reason.
"""
from __future__ import annotations

import re

NUM = r"\$?\s?([0-9][0-9,]*\.?[0-9]*)([kKmMbB](?![A-Za-z]))?"
RE_UPDOWN = re.compile(r"up or down|up-or-down|updown", re.I)
RE_INTRADAY = re.compile(r"(-5m|-15m|-1h|hourly|-4h|-daily|daily-)", re.I)
RE_BETWEEN = re.compile(r"\bbetween\b", re.I)
RE_TOUCH = re.compile(r"^(?:Will )?(?P<asset>.+?) (?P<verb>reach|hit|dip to|drop to|fall to|dip below|rise to|go above|go below)\s+" + NUM, re.I)
RE_TERM = re.compile(r"^(?:Will )?(?:the price of )?(?P<asset>.+?) (?:be |close )?(?P<verb>above|below|less than|greater than|higher than|lower than|over|under)\s+" + NUM + r".*\bon\b", re.I)
RE_PAIR = re.compile(r"\b([A-Z0-9]{2,10})\s?/\s?(USDT|USDC|USD)\b")
MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                           "september", "october", "november", "december"])}
RE_RANGE = re.compile(r"\b(" + "|".join(MONTHS) + r")\s+(\d{1,2})\s?[-–—]\s?(?:(" + "|".join(MONTHS) + r")\s+)?(\d{1,2})\b", re.I)
RE_INMONTH = re.compile(r"\bin\s+(" + "|".join(MONTHS) + r")\b", re.I)
RE_AT_TIME = re.compile(r"\bat\s+\d{1,2}(:\d\d)?\s?(AM|PM)\b", re.I)

UP_VERBS = {"reach", "hit", "rise to", "go above"}
DOWN_VERBS = {"dip to", "drop to", "fall to", "dip below", "go below"}
ABOVE = {"above", "greater than", "higher than", "over"}

NAME2SYM = {"bitcoin": "BTC", "btc": "BTC", "ethereum": "ETH", "eth": "ETH", "solana": "SOL", "sol": "SOL",
            "xrp": "XRP", "ripple": "XRP", "dogecoin": "DOGE", "doge": "DOGE", "bnb": "BNB", "hyperliquid": "HYPE",
            "hype": "HYPE", "chainlink": "LINK", "link": "LINK", "ethena": "ENA", "cardano": "ADA", "sui": "SUI",
            "avalanche": "AVAX", "litecoin": "LTC", "zcash": "ZEC", "pepe": "PEPE", "lighter": "LIT"}


def parse_num(num: str, suf: str | None) -> float | None:
    try:
        v = float(num.replace(",", ""))
    except ValueError:
        return None
    return v * {"k": 1e3, "m": 1e6, "b": 1e9}.get((suf or "").lower(), 1.0)


def parse_market(question: str, description: str = "", series: str = "", tags: str = "", slug: str = "",
                 neg_risk: bool = False, group_item_title: str = "") -> dict:
    """Return dict(ok, reason, payoff, asset, pair, source, strike, direction). direction: +1 up / -1 down
    (TOUCH: barrier side; TERMINAL: YES iff close above (+1) / below (-1) strike)."""
    q = (question or "").strip()
    d = description or ""
    out = dict(ok=False, reason="", payoff=None, asset=None, pair=None, source=None, strike=None, direction=None)
    blob = " ".join([q, series or "", slug or "", tags or ""])
    if RE_UPDOWN.search(blob):
        return {**out, "reason": "crypto_updown"}
    if neg_risk or RE_BETWEEN.search(q):
        return {**out, "reason": "negrisk_bracket"}
    if RE_INTRADAY.search(series or "") or RE_AT_TIME.search(q):
        return {**out, "reason": "intraday_recurrence"}
    if re.search(r"\bfirst\b|\ball[- ]time high\b", q, re.I):
        return {**out, "reason": "unparsed_wording"}  # "hit $100k or $110k first" races, ATH markets
    mt, mm = RE_TOUCH.match(q), RE_TERM.match(q)
    if mt:
        verb = mt.group("verb").lower()
        out.update(payoff="TOUCH", direction=1 if verb in UP_VERBS else -1, strike=parse_num(mt.group(3), mt.group(4)))
        asset = mt.group("asset")
        g = group_item_title or ""
        if "↓" in g:
            out["direction"] = -1
        elif "↑" in g:
            out["direction"] = 1
    elif mm:
        verb = mm.group("verb").lower()
        out.update(payoff="TERMINAL", direction=1 if verb in ABOVE else -1, strike=parse_num(mm.group(3), mm.group(4)))
        asset = mm.group("asset")
    else:
        return {**out, "reason": "unparsed_wording"}
    asset = re.sub(r"^(the price of|price of)\s+", "", asset.strip(), flags=re.I).lower()
    out["asset"] = NAME2SYM.get(asset)
    p = RE_PAIR.search(d)
    if p:
        out["pair"] = p.group(1) + p.group(2)
        if out["asset"] is None:
            out["asset"] = p.group(1)
    dl = d.lower()
    out["source"] = "binance" if "binance" in dl else ("other" if d else "unknown")
    if out["strike"] is None or out["strike"] <= 0:
        return {**out, "reason": "bad_strike"}
    if out["asset"] is None:
        return {**out, "reason": "unknown_asset"}
    if out["source"] != "binance" or not out["pair"] or not out["pair"].endswith("USDT"):
        return {**out, "reason": "non_binance_source"}
    # description must agree with wording on the payoff rule
    if out["payoff"] == "TOUCH" and not ('"high"' in dl or '"low"' in dl or "high" in dl or "low" in dl):
        return {**out, "reason": "rule_mismatch"}
    if out["payoff"] == "TERMINAL" and "close" not in dl:
        return {**out, "reason": "rule_mismatch"}
    out["ok"] = True
    return out


def touch_window_start(question: str, end_ts: float, start_ts: float) -> tuple[float, str]:
    """Window start (epoch s) of a TOUCH market: 00:00 ET of the first date in the title.
    "Month D-D" / "Month D-Month D" -> that first date; "in Month" -> first of month; otherwise
    ("by <date>" etc.) the market's own start. Year is inferred from the scheduled end."""
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    end_et = datetime.fromtimestamp(end_ts - 3600, et)  # end is 00:00 ET of the day after the last date
    q = question or ""
    m = RE_RANGE.search(q)
    if m:
        mon, day = MONTHS[m.group(1).lower()], int(m.group(2))
        year = end_et.year if mon <= end_et.month else end_et.year - 1
        try:
            return datetime(year, mon, day, tzinfo=et).timestamp(), "range"
        except ValueError:
            pass
    m = RE_INMONTH.search(q)
    if m:
        mon = MONTHS[m.group(1).lower()]
        year = end_et.year if mon <= end_et.month else end_et.year - 1
        return datetime(year, mon, 1, tzinfo=et).timestamp(), "month"
    return float(start_ts), "listing"
