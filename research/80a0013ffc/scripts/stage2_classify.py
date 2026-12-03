#!/usr/bin/env python3
"""
Stage 2 Tier 1 (Trade/Position) & Tier 2 (Account) Long-Shot Classification Pipeline.
Reads cached outputs from ../data/ and produces:
  - ../data/classified_positions.json
  - ../data/account_summary.json
  - ../data/candidate_registry.csv
  - ../data/cross_cuts.json

Methodological safeguards implemented:
  1. Ex-ante scheduled `endDate` horizon clock (never realized `closedTime`), with
     date-only midnight-UTC fallbacks flagged separately (`DATE_ONLY_MIDNIGHT_UTC`).
  2. Strictly SYMMETRIC late/post-end cutoff applied identically to winners, losers,
     and unresolved positions (zero outcome conditioning).
  3. Symmetric unresolved-market rule: ONLY authoritatively resolved markets
     (`settled_price is not None`) enter realized statistics; open/unresolved positions
     (including open swings/partials) are tracked in a separate summary.
  4. Four-way exit mode separating pre-settlement `SETTLEMENT_CASHOUT`
     (`sell_ratio >= 0.80` & `exit_vwap >= 0.85`) from genuine intermediate
     `CONVEXITY_SWING` (`sell_ratio >= 0.80` & `exit_vwap < 0.85`).
  5. Canonical underlying event grouping (`canonical_event_key`) collapsing nested
     deadline rungs so correlated dates are not double-counted in event counts,
     clustered bootstraps, or Z-scores.
  6. Tightened partial-hedge exclusion (`other_usdc >= 0.15 * buy_usdc` OR `>= $5,000`).
  7. Explicit cohort separation (`ORGANIC_FLOW` vs `LEADERBOARD`) and all-clean vs
     multi-event (`ev >= 6`) views, with `n_boot = 2000` event-clustered 90% CIs and
     leave-top-1-out, leave-top-2-out, and drop-worst-1 sensitivity on every slice.

Self-contained, Python 3.9+ stdlib only.
"""
import csv
import datetime
import json
import math
import random
import re
import statistics
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
WALLETS_DIR = DATA_DIR / "wallets"

DEADLINE_SUFFIX_RE = re.compile(
    r"-(?:by|before|on-or-before|through|until|in)-"
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
    r"aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|q[1-4]|20\d\d)"
    r"(?:-\d{1,2})?(?:-20\d\d)?(?:-\d+)?$",
    re.IGNORECASE,
)


def canonicalize_event_slug(event_slug: str, slug: str, condition_id: str) -> str:
    """
    Collapse nested deadline rungs (e.g., `...-by-nov-30-2026` and `...-by-dec-31-2026`)
    under a canonical underlying event key so correlated maturity rungs are not
    double-counted as independent trials, while preserving distinct daily weather dates
    and distinct sports matches.
    """
    base = (event_slug or slug or condition_id or "").strip().lower()
    if not base:
        return condition_id.lower()
    # Strip trailing random Gamma numeric disambiguator (e.g. -20260729232808632) if >= 10 digits
    base = re.sub(r"-\d{10,}$", "", base)
    # Strip deadline rung suffix (by/before/until <month> <day> <year>)
    canon = DEADLINE_SUFFIX_RE.sub("", base)
    # Also strip trailing `-by-end-of-202x` or `-in-202x` on deadline ladders
    canon = re.sub(r"-(?:by-end-of|before-end-of)-20\d\d$", "", canon)
    return canon or base


def parse_iso_ts(s):
    if not s:
        return None
    try:
        s_clean = str(s).strip().replace("Z", "+00:00").replace(" ", "T")
        if len(s_clean) == 10:
            s_clean += "T00:00:00+00:00"
        return datetime.datetime.fromisoformat(s_clean).timestamp()
    except Exception:
        return None


def classify_ex_ante_end_date(meta: dict, cmeta: dict):
    """
    Extract ex-ante scheduled endDate (NEVER realized closedTime).
    Returns (end_ts, end_date_precision, raw_str) where precision is one of:
      - 'EXACT_TIMESTAMP': scheduled ISO timestamp with non-midnight time component
      - 'DATE_ONLY_MIDNIGHT_UTC': date-only YYYY-MM-DD or T00:00:00Z fallback
      - 'MISSING': no ex-ante endDate available
    """
    candidates = [
        meta.get("endDate"),
        cmeta.get("end_date_iso"),
    ]
    best_fallback = None
    for raw in candidates:
        if not raw:
            continue
        s = str(raw).strip()
        ts = parse_iso_ts(s)
        if ts is None:
            continue
        is_date_only = (
            len(s) <= 10
            or "T00:00:00" in s
            or " 00:00:00" in s
        )
        if not is_date_only:
            return ts, "EXACT_TIMESTAMP", s
        if best_fallback is None:
            best_fallback = (ts, "DATE_ONLY_MIDNIGHT_UTC", s)
    if best_fallback is not None:
        return best_fallback
    return None, "MISSING", None


def infer_category(title: str, slug: str, event_slug: str, meta: dict, cmeta: dict) -> str:
    raw_cat = (meta.get("category") or "").strip().lower()
    tag_set = {str(t).strip().lower() for t in (cmeta.get("tags") or [])}

    # 1. Authoritative Polymarket CLOB/Gamma exact tag precedence (avoids substring collisions like "awards"->"war")
    if tag_set & {"weather", "daily temperature", "highest temperature", "climate"} or raw_cat == "weather":
        return "Weather"
    if tag_set & {"sports", "esports", "soccer", "nba", "nfl", "mlb", "nhl", "tennis", "ufc", "mma", "golf", "cricket", "f1", "basketball", "football", "hockey", "baseball", "boxing", "cfb", "ncaa"} or raw_cat == "sports":
        return "Sports"
    if tag_set & {"crypto", "crypto prices", "bitcoin", "ethereum", "solana", "defi", "memecoins"} or raw_cat == "crypto":
        return "Crypto"
    if tag_set & {"economy", "economics", "finance", "fed", "fed rates", "fomc", "macro indicators", "economic policy", "stocks", "earnings", "business", "equities", "commodities"} or raw_cat in ("economics", "finance", "business"):
        return "Economics/Finance"
    if tag_set & {"culture", "pop culture", "pop-culture", "music", "awards", "eurovision", "movies", "tech", "ai", "science", "entertainment", "celebrities"} or raw_cat in ("culture", "pop-culture", "tech", "science"):
        return "Culture/Tech"
    if tag_set & {"politics", "geopolitics", "elections", "world", "us politics", "middle east", "iran", "ukraine", "china"} or raw_cat in ("politics", "geopolitics", "world"):
        return "Politics/Geopolitics"

    # 2. Word-boundary text fallback when tags are absent
    text = f" {title} {slug} {event_slug} {raw_cat} ".lower()
    if any(k in text for k in ["temperature", "weather", "highest temp", "°f", "°c", "hurricane", "precipitation", "snowfall"]):
        return "Weather"
    if re.search(r"\b(nba|nfl|mlb|nhl|ufc|fifa|world cup|premier league|champions league|tennis|atp|wta|f1|ncaa|super bowl|esports|counter-strike|cs2|dota|soccer|cricket|golf|pga|moneyline)\b", text) or "spread:" in text or "o/u " in text:
        return "Sports"
    if re.search(r"\b(bitcoin|btc|ethereum|eth|solana|sol|crypto|xrp|doge|fdv|airdrop|coinbase|binance|memecoin|microstrategy)\b", text) or "up or down" in text:
        return "Crypto"
    if re.search(r"\b(fed|fomc|cpi|inflation|gdp|recession|rate cut|rate hike|interest rate|interest rates|unemployment|payroll|s&p|nasdaq|nvda|nvidia|tsla|tesla|aapl|earnings|tariff|treasury|ipo)\b", text):
        return "Economics/Finance"
    if re.search(r"\b(eurovision|oscar|grammy|emmy|box office|spotify|youtube|tweet|elon|movie|album|gta|spacex|netflix|tiktok|nobel)\b", text):
        return "Culture/Tech"
    if re.search(r"\b(trump|biden|harris|election|president|senate|congress|governor|prime minister|parliament|nominee|ukraine|russia|israel|iran|china|taiwan|ceasefire|nato|war|regime|supreme court|hamas|gaza)\b", text):
        return "Politics/Geopolitics"
    return "Other"


def get_price_band(p: float):
    if 0.005 <= p <= 0.05:
        return "ULTRA"
    if 0.05 < p <= 0.15:
        return "CORE"
    if 0.15 < p <= 0.25:
        return "NEAR"
    return None


def event_clustered_bootstrap_roi(positions, n_boot=2000, seed=42):
    """Clustered bootstrap over canonical_event_key for ROI 5th/50th/95th percentiles."""
    by_ev = defaultdict(lambda: [0.0, 0.0])  # [staked, pnl]
    for pos in positions:
        ev = pos["canonical_event_key"]
        by_ev[ev][0] += pos["buy_usdc"]
        by_ev[ev][1] += pos["realized_pnl"]
    ev_list = list(by_ev.values())
    n = len(ev_list)
    if n < 2:
        return None, None, None
    rng = random.Random(seed)
    rois = []
    for _ in range(n_boot):
        st = 0.0
        pn = 0.0
        for _ in range(n):
            s, p = ev_list[rng.randrange(n)]
            st += s
            pn += p
        if st > 0:
            rois.append(pn / st)
    if not rois:
        return None, None, None
    rois.sort()
    m = len(rois)
    return rois[int(0.05 * m)], rois[int(0.50 * m)], rois[min(m - 1, int(0.95 * m))]


def compute_clustered_hold_z(positions):
    """
    Implied-odds null Z-score for hold / hold-equivalent positions, conservatively
    clustering correlated positions that share a canonical_event_key via worst-case
    positive correlation (event std = sum of constituent position stds).
    """
    if not positions:
        return None
    ev_pnl = defaultdict(float)
    ev_std_sum = defaultdict(float)
    for p in positions:
        ev = p["canonical_event_key"]
        ev_pnl[ev] += p["realized_pnl"]
        sd = p["buy_usdc"] * math.sqrt((1.0 - p["entry_vwap"]) / max(0.005, p["entry_vwap"]))
        ev_std_sum[ev] += sd
    var_total = sum(sd ** 2 for sd in ev_std_sum.values())
    if var_total <= 0:
        return None
    return round(sum(ev_pnl.values()) / math.sqrt(var_total), 3)


def summarize_slice(plist, n_boot=2000, seed=42):
    """Comprehensive slice summary with event-clustered bootstrap 90% CI & leave-k-out sensitivity."""
    if not plist:
        return {
            "n_pos": 0,
            "n_canonical_events": 0,
            "n_wallets": 0,
            "staked_usd": 0.0,
            "pnl_usd": 0.0,
            "roi": None,
            "win_rate": None,
            "vw_entry_price": None,
            "boot_roi_p05": None,
            "boot_roi_p50": None,
            "boot_roi_p95": None,
            "leave_top1_pnl_roi": None,
            "leave_top2_pnl_roi": None,
            "drop_worst1_pnl_roi": None,
            "top1_event_pnl_usd": None,
            "worst1_event_pnl_usd": None,
        }

    st = sum(p["buy_usdc"] for p in plist)
    pn = sum(p["realized_pnl"] for p in plist)
    wins = sum(1 for p in plist if p["realized_pnl"] > 0)
    vw_p = sum(p["entry_vwap"] * p["buy_usdc"] for p in plist) / max(1e-9, st)

    # Aggregate by canonical_event_key for leave-top-k-out & drop-worst-1 sensitivity
    by_ev = defaultdict(lambda: [0.0, 0.0])  # [staked, pnl]
    for p in plist:
        ev = p["canonical_event_key"]
        by_ev[ev][0] += p["buy_usdc"]
        by_ev[ev][1] += p["realized_pnl"]

    ev_items = sorted(by_ev.items(), key=lambda x: -x[1][1])  # desc by event pnl
    top1_pnl = ev_items[0][1][1] if ev_items else 0.0
    worst1_pnl = ev_items[-1][1][1] if ev_items else 0.0

    def roi_excluding(exclude_keys):
        s_rem = sum(v[0] for k, v in by_ev.items() if k not in exclude_keys)
        p_rem = sum(v[1] for k, v in by_ev.items() if k not in exclude_keys)
        if s_rem <= 0:
            return None
        return round(p_rem / s_rem, 4)

    pos_evs = [k for k, v in ev_items if v[1] > 0]
    neg_evs = [k for k, v in reversed(ev_items) if v[1] < 0]

    leave_top1 = roi_excluding({pos_evs[0]}) if len(pos_evs) >= 1 and len(by_ev) >= 2 else (round(pn / st, 4) if st > 0 else None)
    leave_top2 = roi_excluding(set(pos_evs[:2])) if len(pos_evs) >= 2 and len(by_ev) >= 3 else leave_top1
    drop_worst1 = roi_excluding({neg_evs[0]}) if len(neg_evs) >= 1 and len(by_ev) >= 2 else (round(pn / st, 4) if st > 0 else None)

    b05, b50, b95 = event_clustered_bootstrap_roi(plist, n_boot=n_boot, seed=seed)

    return {
        "n_pos": len(plist),
        "n_canonical_events": len(by_ev),
        "n_wallets": len(set(p["user_id"] for p in plist)),
        "staked_usd": round(st, 2),
        "pnl_usd": round(pn, 2),
        "roi": round(pn / max(1e-9, st), 4),
        "win_rate": round(wins / len(plist), 4),
        "vw_entry_price": round(vw_p, 4),
        "boot_roi_p05": round(b05, 4) if b05 is not None else None,
        "boot_roi_p50": round(b50, 4) if b50 is not None else None,
        "boot_roi_p95": round(b95, 4) if b95 is not None else None,
        "leave_top1_pnl_roi": leave_top1,
        "leave_top2_pnl_roi": leave_top2,
        "drop_worst1_pnl_roi": drop_worst1,
        "top1_event_pnl_usd": round(top1_pnl, 2),
        "worst1_event_pnl_usd": round(worst1_pnl, 2),
    }


def build_cross_cut_block(plist, n_boot=2000):
    exact_pos = [p for p in plist if p["end_date_precision"] == "EXACT_TIMESTAMP" and p["ex_ante_hours_to_end"] is not None]
    return {
        "overall": summarize_slice(plist, n_boot=n_boot, seed=101),
        "by_band": {
            b: summarize_slice([p for p in plist if p["price_band"] == b], n_boot=n_boot, seed=200 + i)
            for i, b in enumerate(["ULTRA", "CORE", "NEAR"])
        },
        "by_exit_mode": {
            "HOLD_TO_RESOLUTION": summarize_slice([p for p in plist if p["exit_mode"] == "HOLD_TO_RESOLUTION"], n_boot=n_boot, seed=301),
            "SETTLEMENT_CASHOUT": summarize_slice([p for p in plist if p["exit_mode"] == "SETTLEMENT_CASHOUT"], n_boot=n_boot, seed=302),
            "HOLD_EQUIVALENT_COMBINED": summarize_slice(
                [p for p in plist if p["exit_mode"] in ("HOLD_TO_RESOLUTION", "SETTLEMENT_CASHOUT")],
                n_boot=n_boot,
                seed=303,
            ),
            "CONVEXITY_SWING": summarize_slice([p for p in plist if p["exit_mode"] == "CONVEXITY_SWING"], n_boot=n_boot, seed=304),
            "PARTIAL_FREE_ROLL": summarize_slice([p for p in plist if p["exit_mode"] == "PARTIAL_FREE_ROLL"], n_boot=n_boot, seed=305),
        },
        "by_outcome_side": {
            "YES": summarize_slice([p for p in plist if p["outcome"].lower() == "yes"], n_boot=n_boot, seed=401),
            "NO": summarize_slice([p for p in plist if p["outcome"].lower() == "no"], n_boot=n_boot, seed=402),
            "NAMED_OUTCOME": summarize_slice([p for p in plist if p["outcome"].lower() not in ("yes", "no")], n_boot=n_boot, seed=403),
        },
        "by_category": {
            c: summarize_slice([p for p in plist if p["category"] == c], n_boot=n_boot, seed=500 + i)
            for i, c in enumerate(sorted(set(p["category"] for p in plist)))
        },
        "by_horizon_ex_ante": {
            "1h-24h": summarize_slice([p for p in exact_pos if 1.0 <= p["ex_ante_hours_to_end"] < 24.0], n_boot=n_boot, seed=601),
            "1-7d": summarize_slice([p for p in exact_pos if 24.0 <= p["ex_ante_hours_to_end"] < 168.0], n_boot=n_boot, seed=602),
            "7-30d": summarize_slice([p for p in exact_pos if 168.0 <= p["ex_ante_hours_to_end"] < 720.0], n_boot=n_boot, seed=603),
            ">30d": summarize_slice([p for p in exact_pos if p["ex_ante_hours_to_end"] >= 720.0], n_boot=n_boot, seed=604),
            "date_only_midnight_utc_fallback": summarize_slice(
                [p for p in plist if p["end_date_precision"] == "DATE_ONLY_MIDNIGHT_UTC"], n_boot=n_boot, seed=605
            ),
            "missing_end_date": summarize_slice(
                [p for p in plist if p["end_date_precision"] == "MISSING"], n_boot=n_boot, seed=606
            ),
        },
    }


def main():
    seeds = json.loads((DATA_DIR / "wallet_seeds.json").read_text())
    ingest_meta_path = DATA_DIR / "wallet_ingest_meta.json"
    ingest_meta = json.loads(ingest_meta_path.read_text()) if ingest_meta_path.exists() else {}
    wallets_ingest_meta = ingest_meta.get("wallets", {})

    markets_meta_raw = json.loads((DATA_DIR / "markets_meta.json").read_text())
    clob_path = DATA_DIR / "clob_markets_meta.json"
    clob_meta = json.loads(clob_path.read_text()) if clob_path.exists() else {}

    # Build condition_id -> Gamma meta lookup (supports both cid-keyed and slug-keyed caches)
    meta_by_cid = {}
    meta_by_slug = {}
    for k, m in markets_meta_raw.items():
        if not isinstance(m, dict):
            continue
        cid = (m.get("conditionId") or (k if k.startswith("0x") else "")).lower()
        sl = m.get("slug") or ""
        if cid:
            meta_by_cid[cid] = m
        if sl:
            meta_by_slug[sl] = m

    wallet_files = sorted(WALLETS_DIR.glob("*.json"))
    print(
        f"[INFO] Classifying {len(wallet_files)} cached wallets against "
        f"{len(clob_meta)} CLOB + {len(meta_by_cid)} Gamma market entries..."
    )

    all_clean_ls_positions = []
    all_unresolved_positions = []
    account_summaries = []
    exclusion_counts = defaultdict(int)
    late_filter_symmetry = {
        "total": 0,
        "winners_settled_1": 0,
        "losers_settled_0": 0,
        "unresolved_settled_none": 0,
        "exact_ts_lt_1h": 0,
        "date_only_past_day": 0,
    }
    hedge_filter_detail = {
        "total": 0,
        "triggered_ratio_15pct": 0,
        "triggered_abs_5k_only": 0,
    }

    for wf in wallet_files:
        uid = wf.stem.lower()
        seed_info = seeds.get(uid, {})
        w_imeta = wallets_ingest_meta.get(uid, {})
        cohort = seed_info.get("cohort") or w_imeta.get("cohort") or (
            "ORGANIC_FLOW"
            if any(s.startswith("ORGANIC") for s in seed_info.get("seed_sources", []))
            else "LEADERBOARD"
        )
        is_truncated = bool(w_imeta.get("is_truncated", False))

        recs = json.loads(wf.read_text())
        if not recs:
            continue

        type_counts = defaultdict(int)
        smc_cids = set()
        smc_events = set()

        pos_map = {}
        cids_outcomes_usdc = defaultdict(lambda: defaultdict(float))

        for r in recs:
            rtype = r.get("type") or ""
            type_counts[rtype] += 1
            cid = (r.get("condition_id") or "").lower()
            ev_slug = r.get("event_slug") or r.get("slug") or cid

            if rtype in ("SPLIT", "MERGE", "CONVERSION"):
                if cid:
                    smc_cids.add(cid)
                if ev_slug:
                    smc_events.add(ev_slug)
            elif rtype == "TRADE":
                side = r.get("side") or ""
                oidx = r.get("outcome_index")
                if oidx is None:
                    oidx = 0 if str(r.get("outcome") or "").lower() == "yes" else 1
                key = (cid, int(oidx))
                p = float(r.get("price") or 0)
                sz = float(r.get("size") or 0)
                usdc = float(r.get("usdc_size") or (p * sz))
                ts = float(r.get("timestamp") or 0)
                if key not in pos_map:
                    pos_map[key] = {
                        "user_id": uid,
                        "condition_id": cid,
                        "outcome_index": int(oidx),
                        "outcome": r.get("outcome") or ("Yes" if oidx == 0 else "No"),
                        "token_id": str(r.get("token_id") or ""),
                        "title": r.get("title") or "",
                        "slug": r.get("slug") or "",
                        "event_slug": ev_slug,
                        "buy_shares": 0.0,
                        "buy_usdc": 0.0,
                        "buy_fills": 0,
                        "buy_prices": [],
                        "sell_shares": 0.0,
                        "sell_usdc": 0.0,
                        "sell_fills": 0,
                        "sell_prices": [],
                        "first_buy_ts": None,
                        "last_buy_ts": None,
                        "first_sell_ts": None,
                        "last_sell_ts": None,
                    }
                pos = pos_map[key]
                if side == "BUY":
                    pos["buy_shares"] += sz
                    pos["buy_usdc"] += usdc
                    pos["buy_fills"] += 1
                    pos["buy_prices"].append(p)
                    pos["first_buy_ts"] = ts if pos["first_buy_ts"] is None else min(pos["first_buy_ts"], ts)
                    pos["last_buy_ts"] = ts if pos["last_buy_ts"] is None else max(pos["last_buy_ts"], ts)
                    cids_outcomes_usdc[cid][int(oidx)] += usdc
                elif side == "SELL":
                    pos["sell_shares"] += sz
                    pos["sell_usdc"] += usdc
                    pos["sell_fills"] += 1
                    pos["sell_prices"].append(p)
                    pos["first_sell_ts"] = ts if pos["first_sell_ts"] is None else min(pos["first_sell_ts"], ts)
                    pos["last_sell_ts"] = ts if pos["last_sell_ts"] is None else max(pos["last_sell_ts"], ts)

        # Account-level structural ratios
        total_act = sum(type_counts.values())
        smc_count = type_counts["SPLIT"] + type_counts["MERGE"] + type_counts["CONVERSION"]
        smc_ratio = smc_count / max(1, total_act)

        total_cids_bought = len(cids_outcomes_usdc)
        two_sided_cids = 0
        for cid, omap in cids_outcomes_usdc.items():
            if len(omap) >= 2:
                vals = sorted(omap.values())
                if (vals[0] >= 0.10 * vals[-1] and vals[0] >= 10.0) or vals[0] >= 5000.0:
                    two_sided_cids += 1
        two_sided_ratio = two_sided_cids / max(1, total_cids_bought)

        # Event-level multi-outcome coverage for NegRisk bundle arb detection
        event_legs = defaultdict(list)
        for key, pos in pos_map.items():
            if pos["buy_shares"] > 0 and pos["buy_usdc"] >= 10.0:
                vwap = pos["buy_usdc"] / pos["buy_shares"]
                event_legs[pos["event_slug"]].append((pos["condition_id"], pos["outcome_index"], vwap, pos["buy_usdc"]))

        bundle_arb_events = set()
        for ev, legs in event_legs.items():
            unique_cids = set(x[0] for x in legs)
            sum_p = sum(x[2] for x in legs)
            if len(unique_cids) >= 4 and sum_p >= 0.75:
                bundle_arb_events.add(ev)
            elif len(unique_cids) >= 8:
                bundle_arb_events.add(ev)

        total_wallet_buy_usdc = sum(p["buy_usdc"] for p in pos_map.values())
        clean_ls_pos = []
        open_ls_pos = []
        raw_ls_count = 0

        for key, pos in pos_map.items():
            if pos["buy_shares"] <= 0:
                continue
            entry_vwap = pos["buy_usdc"] / pos["buy_shares"]
            band = get_price_band(entry_vwap)
            if not band:
                continue
            raw_ls_count += 1

            # Truncation guard
            if pos["sell_shares"] > pos["buy_shares"] * 1.10:
                exclusion_counts["TRUNCATED_HISTORY"] += 1
                continue

            # Filter 1: Dust
            if pos["buy_usdc"] < 10.0:
                exclusion_counts["DUST"] += 1
                continue

            cid = pos["condition_id"]
            ev_slug = pos["event_slug"]

            # Filter 2: Tightened Two-Sided / Partial-Hedge Exclusion
            omap = cids_outcomes_usdc.get(cid, {})
            if len(omap) >= 2:
                other_usdc = sum(v for k, v in omap.items() if k != pos["outcome_index"])
                ratio_hit = (other_usdc >= 0.15 * pos["buy_usdc"] and other_usdc >= 10.0)
                abs_hit = (other_usdc >= 5000.0)
                if ratio_hit or abs_hit:
                    exclusion_counts["TWO_SIDED_OR_HEDGE"] += 1
                    hedge_filter_detail["total"] += 1
                    if ratio_hit:
                        hedge_filter_detail["triggered_ratio_15pct"] += 1
                    else:
                        hedge_filter_detail["triggered_abs_5k_only"] += 1
                    continue

            # Filter 3: NegRisk Bundle Arb / Split-Merge-Convert
            if cid in smc_cids or ev_slug in smc_events or ev_slug in bundle_arb_events:
                exclusion_counts["NEGRISK_OR_SMC_ARB"] += 1
                continue

            # Authoritative market metadata (CLOB for resolution truth + Gamma for ex-ante endDate/eventSlug)
            cmeta = clob_meta.get(cid) or {}
            meta = meta_by_cid.get(cid) or meta_by_slug.get(pos["slug"]) or {}
            gamma_ev_slug = meta.get("eventSlug") or ev_slug
            canon_ev_key = canonicalize_event_slug(gamma_ev_slug, pos["slug"], cid)

            closed = bool(cmeta.get("closed")) or bool(meta.get("closed"))
            is_negrisk = bool(cmeta.get("neg_risk")) or bool(meta.get("negRisk"))
            settled_price = None

            # 1. Authoritative CLOB token winner flag
            if cmeta and not cmeta.get("not_found") and cmeta.get("tokens"):
                toks = cmeta["tokens"]
                matched_tok = None
                for t in toks:
                    if pos["token_id"] and t.get("token_id") == pos["token_id"]:
                        matched_tok = t
                        break
                if matched_tok is None and len(toks) > pos["outcome_index"]:
                    matched_tok = toks[pos["outcome_index"]]
                if matched_tok is not None and any(t.get("winner") is True for t in toks):
                    settled_price = 1.0 if matched_tok.get("winner") is True else 0.0
                    closed = True

            # 2. Gamma outcomePrices fallback (only when closed=True)
            out_prices_raw = meta.get("outcomePrices")
            if settled_price is None and closed and out_prices_raw:
                try:
                    op = json.loads(out_prices_raw) if isinstance(out_prices_raw, str) else out_prices_raw
                    if len(op) > pos["outcome_index"]:
                        val = float(op[pos["outcome_index"]])
                        if val >= 0.99:
                            settled_price = 1.0
                        elif val <= 0.01:
                            settled_price = 0.0
                except Exception:
                    pass

            # CRITICAL FIX #1: Ex-ante scheduled endDate clock (NEVER closedTime) + SYMMETRIC late cutoff
            ex_ante_end_ts, end_precision, end_raw = classify_ex_ante_end_date(meta, cmeta)
            ex_ante_hours_to_end = None
            if ex_ante_end_ts is not None and pos["first_buy_ts"]:
                ex_ante_hours_to_end = (ex_ante_end_ts - pos["first_buy_ts"]) / 3600.0

            is_late_excluded = False
            if end_precision == "EXACT_TIMESTAMP" and ex_ante_hours_to_end is not None and ex_ante_hours_to_end < 1.0:
                is_late_excluded = True
                late_filter_symmetry["exact_ts_lt_1h"] += 1
            elif end_precision == "DATE_ONLY_MIDNIGHT_UTC" and ex_ante_hours_to_end is not None and ex_ante_hours_to_end < -24.0:
                # Bought strictly after the entire UTC calendar day of endDate elapsed
                is_late_excluded = True
                late_filter_symmetry["date_only_past_day"] += 1

            if is_late_excluded:
                exclusion_counts["SYMMETRIC_LATE_OR_POST_END"] += 1
                late_filter_symmetry["total"] += 1
                if settled_price == 1.0:
                    late_filter_symmetry["winners_settled_1"] += 1
                elif settled_price == 0.0:
                    late_filter_symmetry["losers_settled_0"] += 1
                else:
                    late_filter_symmetry["unresolved_settled_none"] += 1
                continue

            # Exit metrics & entry span
            rem_shares = max(0.0, pos["buy_shares"] - pos["sell_shares"])
            sell_ratio = pos["sell_shares"] / pos["buy_shares"]
            exit_vwap = (pos["sell_usdc"] / pos["sell_shares"]) if pos["sell_shares"] > 0 else None
            entry_span_hours = 0.0
            if pos["first_buy_ts"] is not None and pos["last_buy_ts"] is not None:
                entry_span_hours = max(0.0, (pos["last_buy_ts"] - pos["first_buy_ts"]) / 3600.0)

            # CRITICAL FIX #2: Symmetric unresolved-market rule & 4-way exit classification
            cat = infer_category(pos["title"], pos["slug"], gamma_ev_slug, meta, cmeta)

            if settled_price is None:
                # Track ALL unresolved markets separately (never admit unresolved swings while excluding unresolved holds!)
                if sell_ratio >= 0.80 and exit_vwap is not None and exit_vwap >= 0.85:
                    open_tag = "OPEN_SETTLEMENT_CASHOUT"
                elif sell_ratio >= 0.80:
                    open_tag = "OPEN_CONVEXITY_SWING"
                elif 0.15 <= sell_ratio < 0.80:
                    open_tag = "OPEN_PARTIAL_FREE_ROLL"
                else:
                    open_tag = "OPEN_HOLD"
                open_rec = {
                    "user_id": uid,
                    "cohort": cohort,
                    "condition_id": cid,
                    "canonical_event_key": canon_ev_key,
                    "category": cat,
                    "price_band": band,
                    "buy_usdc": round(pos["buy_usdc"], 2),
                    "sell_usdc": round(pos["sell_usdc"], 2),
                    "sell_ratio": round(sell_ratio, 3),
                    "exit_vwap": round(exit_vwap, 5) if exit_vwap is not None else None,
                    "open_tag": open_tag,
                }
                open_ls_pos.append(open_rec)
                all_unresolved_positions.append(open_rec)
                continue

            # Authoritatively resolved market -> 4-way exit classification
            if sell_ratio >= 0.80:
                if exit_vwap is not None and exit_vwap >= 0.85:
                    exit_mode = "SETTLEMENT_CASHOUT"
                else:
                    exit_mode = "CONVEXITY_SWING"
            elif 0.15 <= sell_ratio < 0.80:
                exit_mode = "PARTIAL_FREE_ROLL"
            else:
                exit_mode = "HOLD_TO_RESOLUTION"

            eff_sell_usdc = (
                pos["sell_usdc"] * min(1.0, pos["buy_shares"] / max(1e-9, pos["sell_shares"]))
                if pos["sell_shares"] > 0
                else 0.0
            )
            realized_payout = eff_sell_usdc + (rem_shares * settled_price)
            realized_pnl = realized_payout - pos["buy_usdc"]

            # Hold duration diagnostic (uses last_sell_ts for exited positions; closedTime or ex_ante_end_ts for holds)
            closed_ts_diag = parse_iso_ts(meta.get("closedTime"))
            hold_hours = None
            if exit_mode in ("CONVEXITY_SWING", "SETTLEMENT_CASHOUT") and pos["last_sell_ts"] and pos["first_buy_ts"]:
                hold_hours = max(0.0, (pos["last_sell_ts"] - pos["first_buy_ts"]) / 3600.0)
            elif closed_ts_diag and pos["first_buy_ts"]:
                hold_hours = max(0.0, (closed_ts_diag - pos["first_buy_ts"]) / 3600.0)
            elif end_precision == "EXACT_TIMESTAMP" and ex_ante_hours_to_end is not None:
                hold_hours = max(0.0, ex_ante_hours_to_end)

            record = {
                "user_id": uid,
                "user_name": seed_info.get("user_name") or "",
                "cohort": cohort,
                "condition_id": cid,
                "token_id": pos["token_id"],
                "slug": pos["slug"],
                "event_slug": gamma_ev_slug,
                "canonical_event_key": canon_ev_key,
                "title": pos["title"],
                "category": cat,
                "is_negrisk": is_negrisk,
                "outcome": pos["outcome"],
                "outcome_index": pos["outcome_index"],
                "entry_vwap": round(entry_vwap, 5),
                "exit_vwap": round(exit_vwap, 5) if exit_vwap is not None else None,
                "price_band": band,
                "buy_shares": round(pos["buy_shares"], 2),
                "buy_usdc": round(pos["buy_usdc"], 2),
                "buy_fills": pos["buy_fills"],
                "entry_span_hours": round(entry_span_hours, 4),
                "sell_shares": round(pos["sell_shares"], 2),
                "sell_usdc": round(pos["sell_usdc"], 2),
                "sell_fills": pos["sell_fills"],
                "sell_ratio": round(sell_ratio, 3),
                "settled_price": settled_price,
                "exit_mode": exit_mode,
                "realized_payout": round(realized_payout, 2),
                "realized_pnl": round(realized_pnl, 2),
                "roi": round(realized_pnl / pos["buy_usdc"], 4),
                "first_buy_ts": pos["first_buy_ts"],
                "last_buy_ts": pos["last_buy_ts"],
                "last_sell_ts": pos["last_sell_ts"],
                "ex_ante_end_ts": ex_ante_end_ts,
                "end_date_precision": end_precision,
                "ex_ante_hours_to_end": round(ex_ante_hours_to_end, 2) if ex_ante_hours_to_end is not None else None,
                "hold_hours": round(hold_hours, 2) if hold_hours is not None else None,
            }
            clean_ls_pos.append(record)
            all_clean_ls_positions.append(record)

        # Tier 2 Account-Level Characterization
        is_mm_or_arb = (two_sided_ratio > 0.35) or (smc_ratio > 0.15)
        n_ls = len(clean_ls_pos)
        unique_canonical_events = len(set(p["canonical_event_key"] for p in clean_ls_pos))
        ls_staked = sum(p["buy_usdc"] for p in clean_ls_pos)
        ls_payout = sum(p["realized_payout"] for p in clean_ls_pos)
        ls_pnl = ls_payout - ls_staked
        ls_roi = (ls_pnl / ls_staked) if ls_staked > 0 else 0.0

        hold_pos = [p for p in clean_ls_pos if p["exit_mode"] == "HOLD_TO_RESOLUTION"]
        cashout_pos = [p for p in clean_ls_pos if p["exit_mode"] == "SETTLEMENT_CASHOUT"]
        hold_equiv_pos = hold_pos + cashout_pos
        swing_pos = [p for p in clean_ls_pos if p["exit_mode"] in ("CONVEXITY_SWING", "PARTIAL_FREE_ROLL")]

        z_hold = compute_clustered_hold_z(hold_pos)
        z_hold_equiv = compute_clustered_hold_z(hold_equiv_pos)

        boot_p05, boot_p50, boot_p95 = (
            event_clustered_bootstrap_roi(clean_ls_pos, n_boot=2000, seed=42)
            if unique_canonical_events >= 4
            else (None, None, None)
        )

        # Account-level leave-top-1-out ROI
        acct_slice = summarize_slice(clean_ls_pos, n_boot=500, seed=42) if clean_ls_pos else {}

        win_rate = sum(1 for p in clean_ls_pos if p["realized_pnl"] > 0) / max(1, n_ls)
        avg_entry_p = (sum(p["entry_vwap"] * p["buy_usdc"] for p in clean_ls_pos) / ls_staked) if ls_staked > 0 else 0.0
        no_side_share = sum(p["buy_usdc"] for p in clean_ls_pos if p["outcome"].lower() == "no") / max(1e-9, ls_staked)
        swing_share = sum(p["buy_usdc"] for p in swing_pos) / max(1e-9, ls_staked)
        cashout_share = sum(p["buy_usdc"] for p in cashout_pos) / max(1e-9, ls_staked)
        negrisk_share = sum(p["buy_usdc"] for p in clean_ls_pos if p["is_negrisk"]) / max(1e-9, ls_staked)

        cat_staked = defaultdict(float)
        for p in clean_ls_pos:
            cat_staked[p["category"]] += p["buy_usdc"]
        top_cat = max(cat_staked.items(), key=lambda x: x[1])[0] if cat_staked else "None"
        top_cat_share = (cat_staked[top_cat] / ls_staked) if ls_staked > 0 and cat_staked else 0.0

        # Tier assignment
        if is_mm_or_arb:
            tier = "EXCLUDED_MM_ARB"
        elif unique_canonical_events < 6 or ls_staked < 500:
            tier = "EXCLUDED_LOW_BREADTH"
        elif ls_staked >= 25000 and ls_roi >= 0.15:
            tier = "TIER_A_PRIORITY_SCALE_EXP"
        elif ls_staked >= 1000 and ls_roi >= 0.15:
            tier = "TIER_B_NIMBLE_SPECIALIST"
        elif ls_staked >= 25000 and ls_roi >= 0.0:
            tier = "TIER_C_LARGE_MODERATE"
        elif ls_roi >= 0.0:
            tier = "TIER_C_MODERATE_POSITIVE"
        else:
            tier = "TIER_D_NEGATIVE_CONTROL"

        size_score = math.log10(max(10.0, ls_staked))
        exp_score = max(-1.0, min(5.0, ls_roi))
        priority_score = round(size_score * exp_score, 3)

        account_summaries.append({
            "user_id": uid,
            "user_name": seed_info.get("user_name") or "",
            "cohort": cohort,
            "is_truncated": is_truncated,
            "seed_sources": ";".join(seed_info.get("seed_sources", [])[:4]),
            "lb_pnl_all": seed_info.get("pnl_all"),
            "tier": tier,
            "priority_score": priority_score,
            "total_activity": total_act,
            "smc_ratio": round(smc_ratio, 4),
            "two_sided_ratio": round(two_sided_ratio, 4),
            "raw_ls_positions": raw_ls_count,
            "clean_ls_positions": n_ls,
            "open_unresolved_positions": len(open_ls_pos),
            "ls_unique_events": unique_canonical_events,
            "ls_staked_usd": round(ls_staked, 2),
            "ls_share_of_total_buy": round(ls_staked / max(1.0, total_wallet_buy_usdc), 4),
            "ls_realized_pnl_usd": round(ls_pnl, 2),
            "ls_roi": round(ls_roi, 4),
            "ls_leave_top1_roi": acct_slice.get("leave_top1_pnl_roi"),
            "ls_win_rate": round(win_rate, 4),
            "ls_vw_entry_price": round(avg_entry_p, 4),
            "hold_z_vs_null": z_hold,
            "hold_equiv_z_vs_null": z_hold_equiv,
            "boot_roi_p05": round(boot_p05, 4) if boot_p05 is not None else None,
            "boot_roi_p50": round(boot_p50, 4) if boot_p50 is not None else None,
            "boot_roi_p95": round(boot_p95, 4) if boot_p95 is not None else None,
            "no_side_share": round(no_side_share, 4),
            "swing_share": round(swing_share, 4),
            "cashout_share": round(cashout_share, 4),
            "negrisk_share": round(negrisk_share, 4),
            "top_category": top_cat,
            "top_cat_share": round(top_cat_share, 4),
            "median_fills_per_pos": round(statistics.median([p["buy_fills"] for p in clean_ls_pos]), 1) if clean_ls_pos else 0,
            "median_entry_span_hours": round(statistics.median([p["entry_span_hours"] for p in clean_ls_pos]), 2) if clean_ls_pos else None,
            "median_hold_hours": round(statistics.median([p["hold_hours"] for p in clean_ls_pos if p["hold_hours"] is not None]), 1)
            if any(p["hold_hours"] is not None for p in clean_ls_pos)
            else None,
        })

    tier_order = {
        "TIER_A_PRIORITY_SCALE_EXP": 0,
        "TIER_B_NIMBLE_SPECIALIST": 1,
        "TIER_C_LARGE_MODERATE": 2,
        "TIER_C_MODERATE_POSITIVE": 3,
        "TIER_D_NEGATIVE_CONTROL": 4,
        "EXCLUDED_LOW_BREADTH": 5,
        "EXCLUDED_MM_ARB": 6,
    }
    account_summaries.sort(key=lambda x: (tier_order.get(x["tier"], 9), -x["priority_score"]))

    # Build strictly separated cohort & breadth position pools
    non_mm_uids = {a["user_id"] for a in account_summaries if a["tier"] != "EXCLUDED_MM_ARB"}
    multi_ev_uids = {a["user_id"] for a in account_summaries if a["tier"] not in ("EXCLUDED_MM_ARB", "EXCLUDED_LOW_BREADTH")}

    org_uids_all = {a["user_id"] for a in account_summaries if a["cohort"] == "ORGANIC_FLOW" and a["user_id"] in non_mm_uids}
    org_uids_multi = {a["user_id"] for a in account_summaries if a["cohort"] == "ORGANIC_FLOW" and a["user_id"] in multi_ev_uids}
    lb_uids_all = {a["user_id"] for a in account_summaries if a["cohort"] == "LEADERBOARD" and a["user_id"] in non_mm_uids}
    lb_uids_multi = {a["user_id"] for a in account_summaries if a["cohort"] == "LEADERBOARD" and a["user_id"] in multi_ev_uids}

    pos_org_all = [p for p in all_clean_ls_positions if p["user_id"] in org_uids_all]
    pos_org_multi = [p for p in all_clean_ls_positions if p["user_id"] in org_uids_multi]
    pos_lb_all = [p for p in all_clean_ls_positions if p["user_id"] in lb_uids_all]
    pos_lb_multi = [p for p in all_clean_ls_positions if p["user_id"] in lb_uids_multi]
    pos_comb_all = [p for p in all_clean_ls_positions if p["user_id"] in non_mm_uids]
    pos_comb_multi = [p for p in all_clean_ls_positions if p["user_id"] in multi_ev_uids]

    # Summarize unresolved positions symmetrically (non-MM wallets)
    unres_non_mm = [u for u in all_unresolved_positions if u["user_id"] in non_mm_uids]
    unresolved_summary = {
        "total_open_non_mm": len(unres_non_mm),
        "total_open_staked_usd": round(sum(u["buy_usdc"] for u in unres_non_mm), 2),
        "by_cohort": {
            c: {
                "n": sum(1 for u in unres_non_mm if u["cohort"] == c),
                "staked_usd": round(sum(u["buy_usdc"] for u in unres_non_mm if u["cohort"] == c), 2),
            }
            for c in ("ORGANIC_FLOW", "LEADERBOARD")
        },
        "by_open_tag": {
            tag: {
                "n": sum(1 for u in unres_non_mm if u["open_tag"] == tag),
                "staked_usd": round(sum(u["buy_usdc"] for u in unres_non_mm if u["open_tag"] == tag), 2),
            }
            for tag in ("OPEN_HOLD", "OPEN_PARTIAL_FREE_ROLL", "OPEN_CONVEXITY_SWING", "OPEN_SETTLEMENT_CASHOUT")
        },
    }

    cohort_wallet_audit = {}
    for c in ("ORGANIC_FLOW", "LEADERBOARD"):
        ca = [a for a in account_summaries if a["cohort"] == c]
        cohort_wallet_audit[c] = {
            "total_wallets": len(ca),
            "truncated_wallets": sum(1 for a in ca if a["is_truncated"]),
            "tier_counts": {t: sum(1 for a in ca if a["tier"] == t) for t in tier_order},
        }

    print("[INFO] Computing n_boot=2000 event-clustered CIs & sensitivity across all cohort slices...")
    cross_cuts = {
        "methodology_version": "2.0_remediated",
        "bootstrap_iterations": 2000,
        "cohort_wallet_audit": cohort_wallet_audit,
        "tier_counts_combined": {t: sum(1 for a in account_summaries if a["tier"] == t) for t in tier_order},
        "exclusions": dict(exclusion_counts),
        "exclusions_detail": {
            "SYMMETRIC_LATE_OR_POST_END": late_filter_symmetry,
            "TWO_SIDED_OR_HEDGE": hedge_filter_detail,
        },
        "unresolved_excluded_symmetrically": unresolved_summary,
        "cohorts": {
            "organic_flow_all_clean": build_cross_cut_block(pos_org_all, n_boot=2000),
            "organic_flow_multi_event": build_cross_cut_block(pos_org_multi, n_boot=2000),
            "leaderboard_all_clean": build_cross_cut_block(pos_lb_all, n_boot=2000),
            "leaderboard_multi_event": build_cross_cut_block(pos_lb_multi, n_boot=2000),
            "combined_all_clean": build_cross_cut_block(pos_comb_all, n_boot=2000),
            "combined_multi_event": build_cross_cut_block(pos_comb_multi, n_boot=2000),
        },
    }

    (DATA_DIR / "classified_positions.json").write_text(json.dumps(all_clean_ls_positions))
    (DATA_DIR / "account_summary.json").write_text(json.dumps(account_summaries, indent=2))
    (DATA_DIR / "cross_cuts.json").write_text(json.dumps(cross_cuts, indent=2))

    if account_summaries:
        with open(DATA_DIR / "candidate_registry.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(account_summaries[0].keys()))
            w.writeheader()
            w.writerows(account_summaries)

    print("=== COHORT WALLET AUDIT ===")
    for c, info in cohort_wallet_audit.items():
        print(f"  {c}: total={info['total_wallets']}, truncated={info['truncated_wallets']}, tiers={info['tier_counts']}")
    print("=== EXCLUSION COUNTS (Tier 1) ===")
    for k, v in exclusion_counts.items():
        print(f"  {k}: {v}")
    print("  Symmetric Late Filter Breakdown:", late_filter_symmetry)
    print("  Hedge Filter Breakdown:", hedge_filter_detail)
    print("=== COHORT OVERALL COMPARISON ===")
    for cname in ("organic_flow_all_clean", "organic_flow_multi_event", "leaderboard_all_clean", "leaderboard_multi_event"):
        ov = cross_cuts["cohorts"][cname]["overall"]
        print(
            f"  {cname:26s}: pos={ov['n_pos']:4d} ev={ov['n_canonical_events']:4d} "
            f"staked=${ov['staked_usd']:11,.0f} roi={str(round(ov['roi']*100,1))+'%' if ov['roi'] is not None else 'N/A':>7s} "
            f"CI90=[{str(round(ov['boot_roi_p05']*100,1))+'%' if ov['boot_roi_p05'] is not None else 'N/A'}, "
            f"{str(round(ov['boot_roi_p95']*100,1))+'%' if ov['boot_roi_p95'] is not None else 'N/A'}] "
            f"L1O={str(round(ov['leave_top1_pnl_roi']*100,1))+'%' if ov['leave_top1_pnl_roi'] is not None else 'N/A'}"
        )


if __name__ == "__main__":
    main()
