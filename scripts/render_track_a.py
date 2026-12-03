#!/usr/bin/env python3
"""Render Track A documents from templates so that every reported number is read from a CSV (rule 9:
programmatic prose-vs-CSV verification). Stdlib only.

  python3 scripts/render_track_a.py            # render every *.md.tmpl -> *.md
  python3 scripts/render_track_a.py --check    # re-render in memory and fail if any committed .md differs

Token syntax inside a template:   [[file.csv ? python-expr-on-row : column | fmt]]
  - file.csv is looked up in the Track A table folders below;
  - the expression must select EXACTLY ONE row (otherwise rendering fails loudly);
  - fmt: int, f1, f2, f3, pct1, pct2, spct1, spct2 (signed), usd0, usdk, usdm, x2, raw.
Numbers typed directly in prose are limited to design parameters / thresholds (not measurements).
"""
import csv
import glob
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS = ["research/track_a/stage2_polymarket/tables", "experiments/A1_yield_engine_replay/results",
        "experiments/A2_synthetic_ladder_replay/results", "experiments/E1_weather_replay/results"]
TOKEN = re.compile(r"\[\[(.+?)\]\]", re.S)
_cache = {}


def cast(v):
    if v == "" or v is None:
        return float("nan")
    if v in ("True", "False"):
        return v == "True"
    try:
        f = float(v)
        return f
    except ValueError:
        return v


def table(name):
    if name not in _cache:
        hits = [os.path.join(ROOT, d, name) for d in DIRS if os.path.exists(os.path.join(ROOT, d, name))]
        if len(hits) != 1:
            raise SystemExit(f"table {name}: found {len(hits)} candidates")
        with open(hits[0], newline="") as f:
            _cache[name] = [{k: cast(v) for k, v in r.items()} for r in csv.DictReader(f)]
    return _cache[name]


def fmt(v, how):
    if how == "raw":
        return str(v)
    if isinstance(v, float) and math.isnan(v):
        return "n/a"
    v = float(v)
    if how == "int":
        return f"{round(v):,}"
    if how in ("f1", "f2", "f3"):
        return f"{v:.{how[1]}f}"
    if how in ("pct1", "pct2"):
        return f"{100 * v:.{how[3]}f}%"
    if how in ("spct1", "spct2"):
        return f"{100 * v:+.{how[4]}f}%"
    if how == "usd0":
        return f"${round(v):,}"
    if how == "usdk":
        return f"${v / 1e3:,.1f}k"
    if how == "usdm":
        return f"${v / 1e6:,.2f}M"
    if how == "x2":
        return f"{v:.2f}×"
    raise SystemExit(f"unknown format {how}")


def resolve(tok, src):
    try:
        head, how = tok.rsplit("|", 1)
        fq, col = head.rsplit(":", 1)
        name, expr = fq.split("?", 1)
    except ValueError:
        raise SystemExit(f"{src}: malformed token [[{tok}]]")
    rows = [r for r in table(name.strip()) if eval(expr.strip(), {"nan": float("nan")}, dict(r))]
    if len(rows) != 1:
        raise SystemExit(f"{src}: token [[{tok}]] matched {len(rows)} rows (need exactly 1)")
    col = col.strip()
    if col not in rows[0]:
        raise SystemExit(f"{src}: column {col} not in {name}")
    return fmt(rows[0][col], how.strip())


def T(f, q, col, how):
    return f"[[{f} ? {q} : {col} | {how}]]"


def m_row(tbl, band, w, label):
    q = f"table=='{tbl}' and band=='{band}' and weighting=='{w}'" + (" and key=='all'" if True else "")
    c = lambda col, how: T("calibration.csv", q, col, how)
    return (f"| {label} | {w.replace('_', '-')} | {c('n_markets', 'int')} | {c('usd', 'usdm')} | {c('avg_price', 'f3')} | {c('hit_rate', 'pct1')} | "
            f"{c('roi_net', 'spct2')} | {c('roi_lo', 'spct2')} … {c('roi_hi', 'spct2')} | {c('p_roi_pos', 'f2')} | {c('lock_days', 'f1')} | "
            f"{c('pre_end_days', 'f1')} | {c('settle_lag_days', 'f1')} | {c('yield_ann', 'spct1')} | {c('yield_lo', 'spct1')} … {c('yield_hi', 'spct1')} | "
            f"{c('yield_ann_floor1d', 'spct1')} |")


def m_role(band, role, w):
    c = lambda col, how: T("calibration.csv", f"table=='band_role' and band=='{band}' and key=='{role}' and weighting=='{w}'", col, how)
    return (f"| {band.replace('c', '¢')} | {role} | {w.replace('_', '-')} | {c('roi_net', 'spct2')} | {c('roi_lo', 'spct2')} … {c('roi_hi', 'spct2')} | "
            f"{c('fee_drag', 'pct2')} | {c('yield_ann', 'spct1')} |")


def m_cat(cat):
    u = lambda col, how: T("calibration.csv", f"table=='p90_category' and band=='90-99.5c' and key=='{cat}' and weighting=='unweighted'", col, how)
    w = lambda col, how: T("calibration.csv", f"table=='p90_category' and band=='90-99.5c' and key=='{cat}' and weighting=='stratum_weighted'", col, how)
    return (f"| {cat} | {u('n_markets', 'int')} | {u('roi_net', 'spct2')} | {u('roi_lo', 'spct2')} … {u('roi_hi', 'spct2')} | {u('yield_ann_floor1d', 'spct1')} | "
            f"{u('n_losing_markets', 'int')} | {w('roi_net', 'spct2')} | {w('roi_lo', 'spct2')} … {w('roi_hi', 'spct2')} |")


def m_str(tbl, key, w, label):
    c = lambda col, how: T("calibration.csv", f"table=='{tbl}' and band=='90-99.5c' and key=='{key}' and weighting=='{w}'", col, how)
    return (f"| {label} | {w.replace('_', '-')} | {c('n_markets', 'int')} | {c('roi_net', 'spct2')} | {c('roi_lo', 'spct2')} … {c('roi_hi', 'spct2')} | "
            f"{c('p_roi_pos', 'f2')} | {c('lock_days', 'f1')} | {c('yield_ann', 'spct1')} | {c('yield_lo', 'spct1')} … {c('yield_hi', 'spct1')} |")


def m_fee(key, w):
    c = lambda col, how: T("calibration.csv", f"table=='p90_fee_regime' and band=='90-99.5c' and key=='{key}' and weighting=='{w}'", col, how)
    return f"| {key} | {w.replace('_', '-')} | {c('roi_net', 'spct2')} | {c('roi_lo', 'spct2')} … {c('roi_hi', 'spct2')} | {c('fee_drag', 'pct2')} |"


def m_cls(plan, cls, label):
    c = lambda col, how: T("autopsy_classes.csv", f"class_rule=='{cls}'", col, how)
    return (f"| {plan.replace('_', ' ')} | {label} | {c('n_markets', 'int')} | {c('usd90_lost', 'usd0')} | {c('share_of_loss_usd', 'pct1')} | "
            f"{c('filtered_out_share', 'pct1')} |")


def m_rule(rule, period):
    c = lambda col, how: T("exclusion_rules.csv", f"rule=='{rule}' and period=='{period}'", col, how)
    return (f"| `{rule}` | {period} | {c('usd_kept_share', 'pct1')} | {c('n_losing_markets', 'int')} | {c('loss_usd_removed_share', 'pct1')} | "
            f"{c('win_profit_removed_share', 'pct1')} | {c('roi_net', 'spct2')} | {c('roi_lo', 'spct2')} … {c('roi_hi', 'spct2')} | {c('yield_ann', 'spct1')} | "
            f"{c('yield_lo', 'spct1')} … {c('yield_hi', 'spct1')} |")


def m_cmb(by, key, label):
    c = lambda col, how: T("combo_calibration.csv", f"by=='{by}' and key=='{key}'", col, how)
    return (f"| {label} | {c('n_markets', 'int')} | {c('usd', 'usd0')} | {c('avg_price', 'f3')} | {c('hit_rate', 'pct1')} | {c('roi_net', 'spct1')} | "
            f"{c('roi_lo', 'spct1')} … {c('roi_hi', 'spct1')} |")


def m_cor(cluster, subset, label):
    c = lambda col, how: T("upset_correlation.csv", f"cluster=='{cluster}' and subset=='{subset}'", col, how)
    return (f"| {label} | {c('n_pairs', 'int')} | {c('rho_upset', 'f3')} | {c('rho_lo', 'f3')} … {c('rho_hi', 'f3')} | {c('joint_win_rate', 'pct1')} | "
            f"{c('product_of_marginals', 'pct1')} | {c('joint_win_lift', 'f3')} | {c('lift_lo', 'f3')} … {c('lift_hi', 'f3')} |")


def m_a1(variant, period):
    c = lambda col, how: T("a1_summary.csv", f"variant=='{variant}' and period=='{period}'", col, how)
    return (f"| `{variant}` | {period} | {c('orders', 'int')} | {c('n', 'int')} | {c('fill_rate_shares', 'pct1')} | {c('n_events', 'int')} | {c('cost', 'usd0')} | "
            f"{c('avg_price', 'f3')} | {c('hit_rate', 'pct1')} | {c('n_losing_markets', 'int')} | {c('roi_net', 'spct2')} | {c('roi_lo', 'spct2')} … {c('roi_hi', 'spct2')} | "
            f"{c('p_roi_pos', 'f2')} | {c('lock_days', 'f1')} | {c('settle_lag_days', 'f1')} | {c('yield_ann_locked', 'spct1')} | {c('yield_lo', 'spct1')} … {c('yield_hi', 'spct1')} | "
            f"{c('bankroll_return_ann', 'spct1')} | {c('avg_utilization', 'pct1')} | {c('max_drawdown_pct_bankroll', 'f1')}% |")


def m_stress(variant, period, scale):
    def c(m, col, how):
        return T("a1_stress_mc.csv", f"variant=='{variant}' and period=='{period}' and engine=='parametric' and scale=={scale} and rho==0.3 and upset_mult=={m}", col, how)
    cells = " | ".join(f"{c(m, 'median_return_52w', 'spct1')} | {c(m, 'p05_return_52w', 'spct1')} | {c(m, 'dd_p95', 'pct1')} | {c(m, 'p_dd50', 'pct1')} | {c(m, 'p_ruin', 'pct2')}" for m in (1, 2, 3))
    return f"| `{variant}` | {period} | {scale}× | {cells} |"


def m_lad(pool, period, k):
    c = lambda col, how: T("a2_ladders.csv", f"pool=='{pool}' and period=='{period}' and k=={k}", col, how)
    return (f"| {pool} | {period} | {k} | {c('iid_p_complete', 'pct1')} | {c('iid_payout_if_complete', 'x2')} | {c('iid_ev_per_dollar', 'spct1')} | "
            f"{c('compound_formula_multiple', 'x2')} | {c('flat_singles_sum_roi_k_legs', 'spct1')} | {c('n_ladders', 'int')} | {c('censored_share', 'pct1')} | "
            f"{c('chrono_p_complete', 'pct1')} | {c('chrono_median_days_complete', 'int')} |")


def m_pool(pool, period):
    c = lambda col, how: T("a2_leg_pools.csv", f"pool=='{pool}' and period=='{period}'", col, how)
    return (f"| {pool} | {period} | {c('n_legs', 'int')} | {c('n_events', 'int')} | {c('win_rate', 'pct1')} | {c('dollar_roi', 'spct2')} | {c('mean_win_multiple', 'f3')} | "
            f"{c('median_leg_cost_usd', 'usd0')} | {c('median_lock_days', 'f1')} | {c('legs_for_3x', 'int')} | {c('legs_for_10x', 'int')} | {c('legs_for_20x', 'int')} |")


def m_arch(by, key, label):
    c = lambda col, how: T("wallet_archetypes.csv", f"by=='{by}' and key=='{key}'", col, how)
    return (f"| {label} | {c('n_pos', 'int')} | {c('n_wallets', 'int')} | {c('cost', 'usdm')} | {c('avg_price', 'f3')} | {c('hit_rate', 'pct1')} | {c('roi', 'spct2')} | "
            f"{c('lock_days', 'f1')} | {c('pre_end_days', 'f1')} | {c('settle_lag_days', 'f1')} | {c('yield_ann_locked', 'spct1')} | {c('n_losses', 'int')} |")


def m_wb(cohort, subset):
    c = lambda col, how: T("wallet_base_rates_post_structural.csv", f"cohort=='{cohort}' and subset=='{subset}'", col, how)
    return (f"| {cohort} | {subset} | {c('n_wallets', 'int')} | {c('cost', 'usdm')} | {c('pooled_roi', 'spct2')} | {c('share_profitable', 'pct1')} | "
            f"{c('share_ann_return_on_peak_ge_10pct', 'pct1')} | {c('n_robust', 'int')} | {c('share_robust', 'pct1')} | {c('median_ann_return_on_peak', 'spct1')} | "
            f"{c('p75_ann_return_on_peak', 'spct1')} | {c('median_peak_capital', 'usd0')} | {c('median_lock_days', 'f1')} | {c('median_settle_lag_days', 'f1')} | "
            f"{c('median_max_dd_over_peak', 'pct1')} |")


MACROS = {"ARCH": m_arch, "WB": m_wb, "A1": m_a1, "STRESS": m_stress, "LAD": m_lad, "POOL": m_pool, "ROW": m_row, "ROLE": m_role, "CAT": m_cat, "STR": m_str, "FEE": m_fee, "CLS": m_cls, "RULE": m_rule, "CMB": m_cmb, "COR": m_cor}


def expand(text, src):
    out = []
    for line in text.split("\n"):
        if line.startswith("@@"):
            parts = [x.strip() for x in line[2:].split(";;")]
            if parts[0] not in MACROS:
                raise SystemExit(f"{src}: unknown macro {parts[0]}")
            line = MACROS[parts[0]](*parts[1:])
        out.append(line)
    return "\n".join(out)


def render(path):
    text = expand(open(path, encoding="utf-8").read(), os.path.relpath(path, ROOT))
    n = [0]

    def sub(m):
        n[0] += 1
        return resolve(m.group(1), os.path.relpath(path, ROOT))
    return TOKEN.sub(sub, text), n[0]


def main():
    check = "--check" in sys.argv
    tmpls = sorted(glob.glob(os.path.join(ROOT, "README.md.tmpl"))
                   + glob.glob(os.path.join(ROOT, "research/track_a/**/*.md.tmpl"), recursive=True)
                   + glob.glob(os.path.join(ROOT, "experiments/A*/**/*.md.tmpl"), recursive=True)
                   + glob.glob(os.path.join(ROOT, "experiments/E1_weather_replay/*.md.tmpl")))
    bad = total = 0
    for t in tmpls:
        out, n = render(t)
        total += n
        dst = t[:-5]
        if check:
            cur = open(dst, encoding="utf-8").read() if os.path.exists(dst) else None
            ok = cur == out
            bad += not ok
            print(f"{'OK  ' if ok else 'DIFF'} {os.path.relpath(dst, ROOT)}  ({n} csv-bound numbers)")
        else:
            open(dst, "w", encoding="utf-8").write(out)
            print(f"rendered {os.path.relpath(dst, ROOT)}  ({n} csv-bound numbers)")
    print(f"{len(tmpls)} documents, {total} csv-bound numbers" + (f", {bad} mismatching" if check else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
