"""Stage 2.2b — how much of the 90c+ left tail is EX-ANTE filterable?

Run (server): python -m longshot.track_a.rules [--draws 2000]
Reads favs_feat.parquet. Each rule is a keep-mask built ONLY from ex-ante fields (category, structure, scheduled
clock, market-type text class, strictly-causal tape features). A rule is applied identically to winners and losers
(rule 2); the table reports the winners' profit it throws away next to the losers' loss it avoids.
Rules are judged on TRAIN (entries before SPLIT) and re-scored untouched on TEST (entries on/after SPLIT).
Writes {OUT}/stage2/exclusion_rules.csv, type_table.csv.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from .common import DATA, OUT, market_type, twoway_boot

SPLIT = int(pd.Timestamp("2026-03-01", tz="UTC").timestamp())
BAD_CATS = ("weather", "crypto_other", "crypto_updown")


def load() -> pd.DataFrame:
    f = pd.read_parquet(f"{OUT}/stage2/favs_feat.parquet")
    m = pd.read_parquet(f"{DATA}/markets.parquet").set_index("mkt")
    mt = pd.Series([market_type(q, c) for q, c in zip(m.question, m.category)], index=m.index)
    f["mtype"] = f.mkt.map(mt).to_numpy()
    f["period"] = np.where(f.ts < SPLIT, "train", "test")
    return f


def rule_masks(f: pd.DataFrame) -> dict[str, np.ndarray]:
    tts = f.tts_h.to_numpy()
    R = {
        "R0_none(all 90-99.5c)": np.ones(len(f), bool),
        "R1_excl_weather_crypto": ~f.category.isin(BAD_CATS).to_numpy(),
        "R2_excl_price_path_and_measured_types": ~f.mtype.isin(["price_path", "measured_count"]).to_numpy(),
        "R3_negrisk_only": f.neg_risk.to_numpy(bool),
        "R4_tts>=24h(pre-scheduled only)": tts >= 24,
        "R5_tts>=72h": tts >= 72,
        "R6_no_post_sched": tts >= 0,
        "R7_stable72h(lo72>=0.85)": (f.lo72.to_numpy() >= 0.85),
        "R8_stable72h(lo72>=0.90)": (f.lo72.to_numpy() >= 0.90),
        "R9_cumvol>=10k_shares": f.cumvol_sh.to_numpy() >= 10_000,
        "R10_cumvol>=100k_shares": f.cumvol_sh.to_numpy() >= 100_000,
        "R11_age>=3d": f.age_d.to_numpy() >= 3,
        "R12_price>=0.95": f.price.to_numpy() >= 0.95 - 1e-9,
        "R13_price<0.98": f.price.to_numpy() < 0.98 - 1e-9,
        "R14_maker_only": ~f.taker.to_numpy(bool),
        "R15_lock_ceiling(tts<=30d)": tts <= 720,
    }
    R["C1=R1+R6+R7"] = R["R1_excl_weather_crypto"] & R["R6_no_post_sched"] & R["R7_stable72h(lo72>=0.85)"]
    R["C2=R1+R4+R7+R9"] = R["R1_excl_weather_crypto"] & R["R4_tts>=24h(pre-scheduled only)"] & R["R7_stable72h(lo72>=0.85)"] & R["R9_cumvol>=10k_shares"]
    R["C3=C2+R2"] = R["C2=R1+R4+R7+R9"] & R["R2_excl_price_path_and_measured_types"]
    R["C4=C2+R3(negrisk)"] = R["C2=R1+R4+R7+R9"] & R["R3_negrisk_only"]
    R["C5=C2+R15(tts<=30d)"] = R["C2=R1+R4+R7+R9"] & R["R15_lock_ceiling(tts<=30d)"]
    R["C6=C3+R15"] = R["C3=C2+R2"] & R["R15_lock_ceiling(tts<=30d)"]
    R["C7=C2+R14(maker)"] = R["C2=R1+R4+R7+R9"] & R["R14_maker_only"]
    return R


def score(g: pd.DataFrame, base: pd.DataFrame, draws: int) -> dict:
    if not len(g):
        return dict(n_fills=0)
    cells = g.groupby(["event", "week"], sort=False)[["pnl", "cost", "capd"]].sum().reset_index()
    lo, hi, pp = twoway_boot(cells, "pnl", "cost", draws)
    ylo, yhi, _ = twoway_boot(cells, "pnl", "capd", draws, scale=365.0)
    loss_b = -base.pnl[base.won == 0].sum(); win_b = base.pnl[base.won == 1].sum()
    loss_k = -g.pnl[g.won == 0].sum(); win_k = g.pnl[g.won == 1].sum()
    ev = g.groupby("event").pnl.sum().sort_values(ascending=False)
    ex3 = g[~g.event.isin(ev.index[:3])]
    return dict(n_fills=len(g), n_markets=g.mkt.nunique(), n_events=g.event.nunique(), usd=g.usd.sum(),
                usd_kept_share=g.usd.sum() / base.usd.sum(), n_losing_markets=int(g.mkt[g.won == 0].nunique()),
                loss_usd_removed_share=1 - loss_k / loss_b if loss_b > 0 else np.nan,
                win_profit_removed_share=1 - win_k / win_b if win_b > 0 else np.nan,
                avg_price=g.usd.sum() / g["size"].sum(), hit_rate=(g["size"] * g.won).sum() / g["size"].sum(),
                roi_net=g.pnl.sum() / g.cost.sum(), roi_lo=lo, roi_hi=hi, p_roi_pos=pp,
                lock_days=g.capd.sum() / g.cost.sum(), settle_lag_days=(g.cost * g.lag_d).sum() / g.cost.sum(),
                yield_ann=365 * g.pnl.sum() / g.capd.sum(), yield_lo=ylo, yield_hi=yhi,
                yield_ann_floor1d=365 * g.pnl.sum() / g.capd_f1.sum(),
                roi_ex_top3_events_DIAGNOSTIC=ex3.pnl.sum() / ex3.cost.sum() if len(ex3) else np.nan)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=2000)
    a = ap.parse_args()
    f = load()
    f = f[f.price >= 0.90 - 1e-9].reset_index(drop=True)
    R = rule_masks(f)
    na = {k: int(np.isnan(f[k]).sum()) for k in ("lo72", "lo24")}
    print("fills with no prior print in window (fail the stability rules by construction):", na)
    rows = []
    for period in ("all", "train", "test"):
        pm = np.ones(len(f), bool) if period == "all" else (f.period == period).to_numpy()
        base = f[pm]
        for name, keep in R.items():
            rows.append(dict(rule=name, period=period, **score(f[pm & keep], base, a.draws)))
        print(period, flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(f"{OUT}/stage2/exclusion_rules.csv", index=False, float_format="%.6g")
    tt = []
    for period in ("all", "train", "test"):
        pm = np.ones(len(f), bool) if period == "all" else (f.period == period).to_numpy()
        for k, g in f[pm].groupby("mtype"):
            tt.append(dict(mtype=k, period=period, **score(g, f[pm], a.draws)))
    pd.DataFrame(tt).to_csv(f"{OUT}/stage2/type_table.csv", index=False, float_format="%.6g")
    pd.set_option("display.width", 250)
    s = ["rule", "period", "n_markets", "usd_kept_share", "n_losing_markets", "loss_usd_removed_share", "win_profit_removed_share",
         "hit_rate", "avg_price", "roi_net", "roi_lo", "roi_hi", "p_roi_pos", "lock_days", "yield_ann", "yield_lo", "yield_hi"]
    print(out[s].round(4).to_string(index=False))
    print(pd.DataFrame(tt)[["mtype", "period", "n_markets", "usd", "hit_rate", "avg_price", "roi_net", "roi_lo", "roi_hi", "yield_ann", "n_losing_markets"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
