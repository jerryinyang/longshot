#!/usr/bin/env python3
"""
Stage 2 Reverse-Engineering, Maker/Taker, Sizing-Beta & CLV/MFE Deep-Dive Pipeline.
Reads outputs of stage2_classify.py from ../data/ and produces:
  - ../data/reverse_engineering_dossiers.json
  - ../data/price_history_cache.json
  - ../data/maker_taker_cache.json

Methodological fixes implemented:
  1. Honest `sizing_beta` audit requiring `n >= 5` positions, computed across BOTH
     all multi-event positive-EV accounts AND all multi-event negative-EV controls.
  2. Direct maker/taker role attribution via Data API `/v2/trades?user=...&taker_only=true`
     vs `taker_only=false` matched by `(transaction_hash, token_id, size)` against each
     wallet's long-shot `BUY` fills, PLUS explicit fill timestamp span classification
     distinguishing instantaneous `<3 min` sweeps from genuine `>=1h` laddered accumulation.
  3. Transparent CLV/MFE coverage reporting (`n_mfe_tracked`, `n_clv24_tracked`,
     `mfe_coverage_pct`, `n_losers_mfe_tracked`) across both winners and controls.

Self-contained, Python 3.9+ stdlib only.
"""
import concurrent.futures
import json
import math
import os
import ssl
import statistics
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
WALLETS_DIR = DATA_DIR / "wallets"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ResearchPipeline/2.0)",
    "Accept": "application/json",
}


def make_ssl_context():
    cafile = "/etc/ssl/cert.pem" if os.path.exists("/etc/ssl/cert.pem") else None
    ctx = ssl.create_default_context(cafile=cafile)
    env_ca = os.environ.get("SSL_CERT_FILE")
    if env_ca and os.path.exists(env_ca) and env_ca != cafile:
        ctx.load_verify_locations(cafile=env_ca)
    return ctx


SSL_CTX = make_ssl_context()


def fetch_json(url: str, retries: int = 3, timeout: int = 15):
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            last_err = e
            time.sleep(0.5 * (attempt + 1))
    raise last_err


def fetch_price_history(token_id: str):
    if not token_id:
        return token_id, []
    url = f"https://clob.polymarket.com/prices-history?market={token_id}&interval=max&fidelity=360"
    try:
        d = fetch_json(url, retries=2, timeout=12)
        return token_id, d.get("history", [])
    except Exception:
        return token_id, []


def fetch_user_trades_keys(uid: str, taker_only: bool, max_pages: int = 3, limit: int = 500):
    """Fetch user trades keys `(tx_hash, token_id, round(size,4))` for maker/taker matching."""
    keys = []
    cursor = None
    flag = "true" if taker_only else "false"
    for _ in range(max_pages):
        url = f"https://data-api.polymarket.com/v2/trades?user={uid}&limit={limit}&taker_only={flag}"
        if cursor:
            url += "&cursor=" + urllib.parse.quote(cursor)
        try:
            res = fetch_json(url, retries=2, timeout=15)
        except Exception:
            break
        rows = res.get("data", [])
        for r in rows:
            tx = r.get("transaction_hash") or ""
            tok = str(r.get("token_id") or "")
            sz = round(float(r.get("size") or 0), 4)
            keys.append([tx, tok, sz])
        pag = res.get("pagination") or {}
        cursor = pag.get("next_cursor")
        if not pag.get("has_more") or not cursor or len(rows) < limit:
            break
    return keys


def fetch_maker_taker_for_user(uid: str):
    all_keys = fetch_user_trades_keys(uid, taker_only=False, max_pages=4, limit=500)
    taker_keys = fetch_user_trades_keys(uid, taker_only=True, max_pages=4, limit=500)
    return uid, {"all_keys": all_keys, "taker_keys": taker_keys}


def ols_slope(xs, ys, min_n: int = 5):
    n = len(xs)
    if n < min_n:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs)
    if den <= 1e-12:
        return None
    return round(num / den, 3)


def compute_account_sizing_beta(upos):
    log_p, log_s = [], []
    for p in upos:
        if p["entry_vwap"] > 0 and p["buy_usdc"] > 0:
            log_p.append(math.log(p["entry_vwap"]))
            log_s.append(math.log(p["buy_usdc"]))
    return ols_slope(log_p, log_s, min_n=5), len(log_p)


def classify_archetype(acct: dict) -> str:
    cat = acct["top_category"]
    cat_share = acct["top_cat_share"]
    no_share = acct["no_side_share"]
    swing_share = acct["swing_share"]
    med_hold = acct.get("median_hold_hours")
    negrisk = acct["negrisk_share"]

    if no_share >= 0.65:
        if med_hold is not None and med_hold <= 72:
            return "Late-Stage Contrarian Cheap-NO Fader"
        return "Contrarian Cheap-NO Favorite Fader"
    if swing_share >= 0.50:
        return "Convexity Swing & Free-Roll Harvester"
    if cat == "Sports" and cat_share >= 0.60:
        return "Sports Underdog / High-Variance Specialist"
    if cat == "Weather" and cat_share >= 0.50:
        return "Quantitative Weather / Niche Model Specialist"
    if cat == "Crypto" and cat_share >= 0.50:
        return "Crypto Tail / Volatility Specialist"
    if cat == "Economics/Finance" and cat_share >= 0.50:
        return "Macro / Scheduled-Catalyst Tail Specialist"
    if negrisk >= 0.60:
        return "Selective Multi-Outcome (NegRisk) Contender Picker"
    if cat == "Politics/Geopolitics" and cat_share >= 0.50:
        return "Political / Geopolitical Asymmetric Specialist"
    return "Cross-Domain Opportunistic Long-Shot Operator"


def summarize_betas(betas):
    if not betas:
        return {"n": 0}
    pos_c = sum(1 for b in betas if b > 0)
    strong_pos = sum(1 for b in betas if b > 0.35)
    return {
        "n": len(betas),
        "n_beta_gt_0": pos_c,
        "pct_beta_gt_0": round(pos_c / len(betas), 3),
        "n_beta_gt_0_35": strong_pos,
        "pct_beta_gt_0_35": round(strong_pos / len(betas), 3),
        "median_beta": round(statistics.median(betas), 3),
        "mean_beta": round(sum(betas) / len(betas), 3),
        "min_beta": round(min(betas), 3),
        "max_beta": round(max(betas), 3),
    }


def main():
    t0 = time.time()
    accounts = json.loads((DATA_DIR / "account_summary.json").read_text())
    positions = json.loads((DATA_DIR / "classified_positions.json").read_text())

    pos_by_user = defaultdict(list)
    for p in positions:
        pos_by_user[p["user_id"]].append(p)

    # 1. FULL-POPULATION SIZING_BETA & EXECUTION-SPAN AUDIT (Winners vs Losers, n >= 5)
    pop_betas = {
        "multi_event_positive_ev": [],
        "multi_event_negative_ev_all": [],
        "multi_event_negative_ev_lb": [],
        "multi_event_negative_ev_organic": [],
        "all_non_mm_n_ge_5": [],
    }
    pop_exec = {
        "multi_event_positive_ev": {"laddered_shares": [], "instant_sweep_shares": [], "single_fill_shares": [], "med_spans": []},
        "multi_event_negative_ev": {"laddered_shares": [], "instant_sweep_shares": [], "single_fill_shares": [], "med_spans": []},
    }
    acct_beta_map = {}

    for a in accounts:
        if a["tier"] == "EXCLUDED_MM_ARB":
            continue
        upos = pos_by_user[a["user_id"]]
        beta, n_pos = compute_account_sizing_beta(upos)
        acct_beta_map[a["user_id"]] = (beta, n_pos)
        if beta is not None:
            pop_betas["all_non_mm_n_ge_5"].append(beta)
            if a["tier"] in (
                "TIER_A_PRIORITY_SCALE_EXP",
                "TIER_B_NIMBLE_SPECIALIST",
                "TIER_C_LARGE_MODERATE",
                "TIER_C_MODERATE_POSITIVE",
            ):
                pop_betas["multi_event_positive_ev"].append(beta)
            elif a["tier"] == "TIER_D_NEGATIVE_CONTROL":
                pop_betas["multi_event_negative_ev_all"].append(beta)
                if a["cohort"] == "LEADERBOARD":
                    pop_betas["multi_event_negative_ev_lb"].append(beta)
                else:
                    pop_betas["multi_event_negative_ev_organic"].append(beta)

        if a["tier"] != "EXCLUDED_LOW_BREADTH" and upos:
            grp = "multi_event_negative_ev" if a["tier"] == "TIER_D_NEGATIVE_CONTROL" else "multi_event_positive_ev"
            n_u = len(upos)
            n_single = sum(1 for p in upos if p["buy_fills"] == 1)
            n_instant = sum(1 for p in upos if p["buy_fills"] > 1 and p.get("entry_span_hours", 0.0) < 0.05)
            n_ladder = sum(1 for p in upos if p["buy_fills"] >= 3 and p.get("entry_span_hours", 0.0) >= 1.0)
            pop_exec[grp]["single_fill_shares"].append(n_single / n_u)
            pop_exec[grp]["instant_sweep_shares"].append(n_instant / n_u)
            pop_exec[grp]["laddered_shares"].append(n_ladder / n_u)
            pop_exec[grp]["med_spans"].append(statistics.median([p.get("entry_span_hours", 0.0) for p in upos]))

    sizing_beta_audit = {k: summarize_betas(v) for k, v in pop_betas.items()}
    execution_span_audit = {}
    for grp, d in pop_exec.items():
        if d["med_spans"]:
            execution_span_audit[grp] = {
                "n_accounts": len(d["med_spans"]),
                "median_of_median_entry_span_hours": round(statistics.median(d["med_spans"]), 3),
                "mean_pct_laddered_ge1h": round(sum(d["laddered_shares"]) / len(d["laddered_shares"]), 3),
                "mean_pct_instant_sweep_lt3m": round(sum(d["instant_sweep_shares"]) / len(d["instant_sweep_shares"]), 3),
                "mean_pct_single_fill": round(sum(d["single_fill_shares"]) / len(d["single_fill_shares"]), 3),
            }
        else:
            execution_span_audit[grp] = {"n_accounts": 0}

    # 2. SELECT ACCOUNTS FOR DEEP-DIVE DOSSIERS
    multi_pos = [
        a
        for a in accounts
        if a["tier"]
        in (
            "TIER_A_PRIORITY_SCALE_EXP",
            "TIER_B_NIMBLE_SPECIALIST",
            "TIER_C_LARGE_MODERATE",
            "TIER_C_MODERATE_POSITIVE",
        )
    ]
    selective_pos = sorted(
        [
            a
            for a in accounts
            if a["tier"] == "EXCLUDED_LOW_BREADTH"
            and a["ls_realized_pnl_usd"] >= 500
            and a["ls_unique_events"] >= 2
        ],
        key=lambda x: -x["ls_realized_pnl_usd"],
    )[:8]

    # Pick 4 largest LB Tier D controls + 4 largest ORGANIC_FLOW Tier D controls
    tier_d_lb = sorted(
        [a for a in accounts if a["tier"] == "TIER_D_NEGATIVE_CONTROL" and a["cohort"] == "LEADERBOARD"],
        key=lambda x: -x["ls_staked_usd"],
    )[:4]
    tier_d_org = sorted(
        [a for a in accounts if a["tier"] == "TIER_D_NEGATIVE_CONTROL" and a["cohort"] == "ORGANIC_FLOW"],
        key=lambda x: -x["ls_staked_usd"],
    )[:4]
    tier_d_contrasts = tier_d_lb + tier_d_org

    selected = multi_pos + selective_pos + tier_d_contrasts
    print(
        f"[INFO] Reverse-engineering {len(selected)} dossiers "
        f"(MultiEvPos={len(multi_pos)}, SelectiveLowBreadth={len(selective_pos)}, "
        f"TierD_LB={len(tier_d_lb)}, TierD_ORG={len(tier_d_org)})..."
    )

    # 3. FETCH DIRECT MAKER/TAKER ATTRIBUTION VIA /v2/trades?taker_only=true
    mt_cache_path = DATA_DIR / "maker_taker_cache.json"
    mt_cache = json.loads(mt_cache_path.read_text()) if mt_cache_path.exists() else {}
    mt_todo = [a["user_id"] for a in selected if a["user_id"] not in mt_cache]
    if mt_todo:
        print(f"[INFO] Fetching direct maker/taker trade feeds for {len(mt_todo)} dossier wallets...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            futs = [ex.submit(fetch_maker_taker_for_user, uid) for uid in mt_todo]
            for fut in concurrent.futures.as_completed(futs):
                uid, res = fut.result()
                mt_cache[uid] = res
        mt_cache_path.write_text(json.dumps(mt_cache))

    # 4. FETCH CLOB PRICE HISTORIES FOR CLV/MFE
    hist_cache_path = DATA_DIR / "price_history_cache.json"
    hist_cache = json.loads(hist_cache_path.read_text()) if hist_cache_path.exists() else {}
    tokens_to_fetch = set()
    for a in selected:
        upos = sorted(pos_by_user[a["user_id"]], key=lambda x: -x["buy_usdc"])
        losers = [p for p in upos if p["realized_pnl"] < 0][:10]
        winners = [p for p in upos if p["realized_pnl"] > 0][:8]
        for p in losers + winners:
            tid = p.get("token_id")
            if tid and tid not in hist_cache:
                tokens_to_fetch.add(tid)

    if tokens_to_fetch:
        print(f"[INFO] Fetching CLOB price histories for {len(tokens_to_fetch)} tokens (CLV/MFE)...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            futs = [ex.submit(fetch_price_history, tid) for tid in tokens_to_fetch]
            for fut in concurrent.futures.as_completed(futs):
                tid, hist = fut.result()
                hist_cache[tid] = hist
        hist_cache_path.write_text(json.dumps(hist_cache))

    # 5. BUILD DOSSIERS
    dossiers = []
    archetype_clusters = defaultdict(list)

    for a in selected:
        uid = a["user_id"]
        upos = pos_by_user[uid]
        staked = sum(p["buy_usdc"] for p in upos)

        cat_map = defaultdict(lambda: {"n": 0, "staked": 0.0, "pnl": 0.0})
        band_map = defaultdict(lambda: {"n": 0, "staked": 0.0, "pnl": 0.0})
        mode_map = defaultdict(lambda: {"n": 0, "staked": 0.0, "pnl": 0.0})
        ev_legs = defaultdict(int)
        ev_pnl = defaultdict(float)
        ev_staked = defaultdict(float)

        clean_pos_keys = set()
        for p in upos:
            clean_pos_keys.add((p["condition_id"], p["outcome_index"]))
            c = p["category"]
            cat_map[c]["n"] += 1
            cat_map[c]["staked"] += p["buy_usdc"]
            cat_map[c]["pnl"] += p["realized_pnl"]

            b = p["price_band"]
            band_map[b]["n"] += 1
            band_map[b]["staked"] += p["buy_usdc"]
            band_map[b]["pnl"] += p["realized_pnl"]

            m = p["exit_mode"]
            mode_map[m]["n"] += 1
            mode_map[m]["staked"] += p["buy_usdc"]
            mode_map[m]["pnl"] += p["realized_pnl"]

            ev = p["canonical_event_key"]
            ev_legs[ev] += 1
            ev_pnl[ev] += p["realized_pnl"]
            ev_staked[ev] += p["buy_usdc"]

        sizing_beta, n_beta_pos = acct_beta_map.get(uid, (None, len(upos)))
        if sizing_beta is None:
            sizing_style = f"insufficient_data_n={n_beta_pos}<5"
        elif -0.35 <= sizing_beta <= 0.35:
            sizing_style = "constant_dollar_risk"
        elif sizing_beta > 0.35:
            sizing_style = "scales_up_with_prob"
        else:
            sizing_style = "convex_heavier_on_deeper_tails"

        max_ev_loss = min(ev_pnl.values()) if ev_pnl else 0.0
        max_ev_stake = max(ev_staked.values()) if ev_staked else 0.0
        mean_legs_per_event = round(sum(ev_legs.values()) / max(1, len(ev_legs)), 2)

        # Direct Maker/Taker matching on this wallet's clean LS BUY fills
        mt_data = mt_cache.get(uid) or {"all_keys": [], "taker_keys": []}
        all_trade_set = set(tuple(x) for x in mt_data["all_keys"])
        taker_trade_set = set(tuple(x) for x in mt_data["taker_keys"])

        ls_buy_fills_total = 0
        ls_buy_fills_matched = 0
        ls_taker_fills = 0
        ls_maker_fills = 0
        ls_matched_usdc = 0.0
        ls_maker_usdc = 0.0
        ls_taker_usdc = 0.0

        wf = WALLETS_DIR / f"{uid}.json"
        if wf.exists():
            raw_recs = json.loads(wf.read_text())
            for r in raw_recs:
                if r.get("type") != "TRADE" or r.get("side") != "BUY":
                    continue
                cid = (r.get("condition_id") or "").lower()
                oidx = r.get("outcome_index")
                if oidx is None:
                    oidx = 0 if str(r.get("outcome") or "").lower() == "yes" else 1
                if (cid, int(oidx)) not in clean_pos_keys:
                    continue
                ls_buy_fills_total += 1
                tx = r.get("transaction_hash") or ""
                tok = str(r.get("token_id") or "")
                sz = round(float(r.get("size") or 0), 4)
                p_val = float(r.get("price") or 0)
                usdc = float(r.get("usdc_size") or (float(r.get("size") or 0) * p_val))
                k = (tx, tok, sz)
                if k in all_trade_set:
                    ls_buy_fills_matched += 1
                    ls_matched_usdc += usdc
                    if k in taker_trade_set:
                        ls_taker_fills += 1
                        ls_taker_usdc += usdc
                    else:
                        ls_maker_fills += 1
                        ls_maker_usdc += usdc

        # Entry-span decomposition (distinguishing 0.0h multi-fill sweeps vs >=1h laddering)
        n_pos = len(upos)
        n_single_fill = sum(1 for p in upos if p["buy_fills"] == 1)
        n_instant_sweep = sum(1 for p in upos if p["buy_fills"] > 1 and p.get("entry_span_hours", 0.0) < 0.05)
        n_short_multi = sum(1 for p in upos if p["buy_fills"] > 1 and 0.05 <= p.get("entry_span_hours", 0.0) < 1.0)
        n_laddered = sum(1 for p in upos if p["buy_fills"] >= 2 and p.get("entry_span_hours", 0.0) >= 1.0)
        spans = [p.get("entry_span_hours", 0.0) for p in upos]

        execution_profile = {
            "ls_buy_fills_total": ls_buy_fills_total,
            "ls_buy_fills_mt_matched": ls_buy_fills_matched,
            "mt_coverage_pct": round(ls_buy_fills_matched / max(1, ls_buy_fills_total), 3),
            "maker_fills": ls_maker_fills,
            "taker_fills": ls_taker_fills,
            "maker_fill_share": round(ls_maker_fills / ls_buy_fills_matched, 3) if ls_buy_fills_matched > 0 else None,
            "maker_usdc_share": round(ls_maker_usdc / ls_matched_usdc, 3) if ls_matched_usdc > 0 else None,
            "median_entry_span_hours": round(statistics.median(spans), 3) if spans else None,
            "pct_single_fill_pos": round(n_single_fill / max(1, n_pos), 3),
            "pct_instant_sweep_pos_lt3m": round(n_instant_sweep / max(1, n_pos), 3),
            "pct_short_multi_pos_3m_1h": round(n_short_multi / max(1, n_pos), 3),
            "pct_laddered_pos_ge1h": round(n_laddered / max(1, n_pos), 3),
        }

        # CLV & MFE with explicit transparent denominators
        n_losers_total = sum(1 for p in upos if p["realized_pnl"] < 0)
        loser_mfes = []
        loser_clv24 = []
        all_mfes = []
        all_clv24 = []

        for p in upos:
            tid = p.get("token_id")
            hist = hist_cache.get(tid) or []
            t0_pos = p.get("first_buy_ts")
            vwap = p.get("entry_vwap")
            if not hist or not t0_pos or not vwap or vwap <= 0:
                continue
            post = [pt for pt in hist if pt.get("t", 0) >= t0_pos]
            if not post:
                continue
            max_p = max(float(pt["p"]) for pt in post)
            mfe = max_p / vwap
            p["mfe_ratio"] = round(mfe, 2)
            all_mfes.append(mfe)
            p24 = None
            for pt in post:
                if pt["t"] >= t0_pos + 86400:
                    p24 = float(pt["p"])
                    break
            if p24 is not None:
                c24 = (p24 - vwap) / vwap
                p["clv_24h"] = round(c24, 3)
                all_clv24.append(c24)
            if p["realized_pnl"] < 0:
                loser_mfes.append(mfe)
                if p24 is not None:
                    loser_clv24.append((p24 - vwap) / vwap)

        clv_stats = {
            "total_ls_positions": n_pos,
            "n_mfe_tracked": len(all_mfes),
            "mfe_coverage_pct": round(len(all_mfes) / max(1, n_pos), 3),
            "n_clv24_tracked": len(all_clv24),
            "clv24_coverage_pct": round(len(all_clv24) / max(1, n_pos), 3),
            "n_losers_total": n_losers_total,
            "n_losers_mfe_tracked": len(loser_mfes),
            "n_losers_clv24_tracked": len(loser_clv24),
            "median_mfe_all": round(statistics.median(all_mfes), 2) if all_mfes else None,
            "median_mfe_losers": round(statistics.median(loser_mfes), 2) if loser_mfes else None,
            "pct_losers_peaked_1_5x": round(sum(1 for x in loser_mfes if x >= 1.5) / len(loser_mfes), 3) if loser_mfes else None,
            "median_clv24_all": round(statistics.median(all_clv24), 3) if all_clv24 else None,
            "median_clv24_losers": round(statistics.median(loser_clv24), 3) if loser_clv24 else None,
        }

        top_wins = sorted([p for p in upos if p["realized_pnl"] > 0], key=lambda x: -x["realized_pnl"])[:3]
        top_losses = sorted([p for p in upos if p["realized_pnl"] < 0], key=lambda x: x["realized_pnl"])[:2]

        fp = {
            "sizing_beta": sizing_beta,
            "sizing_beta_n": n_beta_pos,
            "sizing_style": sizing_style,
            "max_event_stake_usd": round(max_ev_stake, 2),
            "max_event_loss_usd": round(max_ev_loss, 2),
            "max_event_concentration": round(max_ev_stake / max(1.0, staked), 3),
            "mean_legs_per_event": mean_legs_per_event,
            "execution_profile": execution_profile,
            "category_breakdown": {
                k: {kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items()}
                for k, v in sorted(cat_map.items(), key=lambda x: -x[1]["staked"])
            },
            "band_breakdown": {
                k: {kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items()}
                for k, v in band_map.items()
            },
            "exit_mode_breakdown": {
                k: {kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items()}
                for k, v in mode_map.items()
            },
            "clv_mfe": clv_stats,
        }
        archetype = classify_archetype(a)
        archetype_clusters[archetype].append(a["user_name"] or uid[:10])

        dossier_group = (
            "MULTI_EVENT_POSITIVE"
            if a in multi_pos
            else ("SELECTIVE_LOW_BREADTH_CAVEAT" if a in selective_pos else "TIER_D_NEGATIVE_CONTROL")
        )
        dossiers.append({
            "dossier_group": dossier_group,
            "account": a,
            "archetype": archetype,
            "fingerprint": fp,
            "sample_winners": [
                {
                    k: w.get(k)
                    for k in (
                        "title", "category", "outcome", "entry_vwap", "exit_vwap", "buy_usdc",
                        "buy_fills", "entry_span_hours", "exit_mode", "realized_pnl", "roi",
                        "hold_hours", "mfe_ratio", "clv_24h",
                    )
                }
                for w in top_wins
            ],
            "sample_losers": [
                {
                    k: l.get(k)
                    for k in (
                        "title", "category", "outcome", "entry_vwap", "exit_vwap", "buy_usdc",
                        "buy_fills", "entry_span_hours", "exit_mode", "realized_pnl", "roi",
                        "hold_hours", "mfe_ratio", "clv_24h",
                    )
                }
                for l in top_losses
            ],
        })

    # Aggregate maker/taker & CLV summary across dossier groups
    group_diagnostics = {}
    for grp in ("MULTI_EVENT_POSITIVE", "SELECTIVE_LOW_BREADTH_CAVEAT", "TIER_D_NEGATIVE_CONTROL"):
        gd = [d for d in dossiers if d["dossier_group"] == grp]
        mk_shares = [d["fingerprint"]["execution_profile"]["maker_usdc_share"] for d in gd if d["fingerprint"]["execution_profile"]["maker_usdc_share"] is not None]
        tot_ls = sum(d["fingerprint"]["clv_mfe"]["total_ls_positions"] for d in gd)
        tot_mfe = sum(d["fingerprint"]["clv_mfe"]["n_mfe_tracked"] for d in gd)
        tot_clv = sum(d["fingerprint"]["clv_mfe"]["n_clv24_tracked"] for d in gd)
        group_diagnostics[grp] = {
            "n_dossiers": len(gd),
            "median_maker_usdc_share": round(statistics.median(mk_shares), 3) if mk_shares else None,
            "clv_mfe_total_positions": tot_ls,
            "clv_mfe_tracked": tot_mfe,
            "clv_mfe_coverage_pct": round(tot_mfe / max(1, tot_ls), 3),
            "clv_24h_tracked": tot_clv,
            "clv_24h_coverage_pct": round(tot_clv / max(1, tot_ls), 3),
        }

    out = {
        "methodology_version": "2.0_remediated",
        "n_dossiers": len(dossiers),
        "sizing_beta_population_audit": sizing_beta_audit,
        "execution_span_population_audit": execution_span_audit,
        "dossier_group_diagnostics": group_diagnostics,
        "archetype_clusters": dict(archetype_clusters),
        "dossiers": dossiers,
    }
    (DATA_DIR / "reverse_engineering_dossiers.json").write_text(json.dumps(out, indent=2))
    print(f"[DONE] Reverse engineering complete in {time.time() - t0:.1f}s ({len(dossiers)} dossiers).")
    print("=== SIZING BETA POPULATION AUDIT (n >= 5) ===")
    for k, v in sizing_beta_audit.items():
        print(f"  {k:34s}: {v}")
    print("=== EXECUTION SPAN POPULATION AUDIT ===")
    for k, v in execution_span_audit.items():
        print(f"  {k:26s}: {v}")
    print("=== DOSSIER GROUP DIAGNOSTICS ===")
    for k, v in group_diagnostics.items():
        print(f"  {k:30s}: {v}")


if __name__ == "__main__":
    main()
