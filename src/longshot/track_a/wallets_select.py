"""Stage 2.3 — dual-cohort favorite-wallet discovery (rule 8: outcome-agnostic sample cohort + separately
reported winner-board seed cohort; round-robin interleaved across categories; no page truncation at selection).

Run (server): python -m longshot.track_a.wallets_select
Writes {DATA}/wallets_sample.txt, wallets_seed.txt and {OUT}/stage2/wallet_selection.csv.

SAMPLE cohort — chosen on favorite-buying ACTIVITY only (no outcome, no PnL):
  >= 8 distinct events and >= $10k of BUY fills at 85c-99.8c in the sampled tape, favorite focus >= 50% of BUY usd,
  two-sided market share <= 20% and SELL/BUY usd <= 0.5 (screens out market makers / inventory flippers).
SEED cohort — wallets from the biggest-winners boards whose winning position paid <= 1.25x (i.e. bought >= 80c).
  Selected on a win => discovery aid only; its statistics are never pooled into base rates.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .common import DATA, OUT


def round_robin(d: pd.DataFrame, by: str, score: str, n: int) -> pd.DataFrame:
    d = d.sort_values(score, ascending=False).copy()
    d["_k"] = d.groupby(by).cumcount()
    return d.sort_values(["_k", score], ascending=[True, False]).head(n).drop(columns="_k")


def main(n_sample: int = 300, n_seed: int = 150):
    m = pd.read_parquet(f"{DATA}/markets.parquet").set_index("mkt")
    t = pd.read_parquet(f"{DATA}/tape.parquet")
    t["usd"] = t.price.astype(float) * t["size"].astype(float)
    t["fav"] = t.buy & (t.price >= 0.85) & (t.price <= 0.998)
    t["event"] = t.mkt.map(m.event).to_numpy()
    t["category"] = t.mkt.map(m.category).to_numpy()
    b = t[t.buy]
    g = b.groupby("wallet", observed=True)
    w = pd.DataFrame(dict(usd_buy=g.usd.sum(), n_buy=g.size(), n_mkts=g.mkt.nunique(), maker_share=1 - g.taker.mean()))
    f = b[b.fav]
    gf = f.groupby("wallet", observed=True)
    w = w.join(pd.DataFrame(dict(usd_fav=gf.usd.sum(), n_fav=gf.size(), n_events_fav=gf.event.nunique(),
                                 usd_fav_98=gf.apply(lambda x: x.usd[x.price >= 0.98].sum()))), how="inner")
    w["usd_sell"] = t[~t.buy].groupby("wallet", observed=True).usd.sum().reindex(w.index).fillna(0)
    sides = b.groupby(["wallet", "mkt"], observed=True).oi.nunique()
    w["two_sided"] = (sides > 1).groupby("wallet", observed=True).mean().reindex(w.index)
    w["focus"] = w.usd_fav / w.usd_buy
    w["sell_ratio"] = w.usd_sell / w.usd_buy
    w["dom_cat"] = f.groupby(["wallet", "category"], observed=True).usd.sum().reset_index().sort_values("usd").drop_duplicates("wallet", keep="last").set_index("wallet").category.reindex(w.index)
    q = w[(w.n_events_fav >= 8) & (w.usd_fav >= 10_000) & (w.focus >= 0.5) & (w.two_sided <= 0.2) & (w.sell_ratio <= 0.5)]
    pick = round_robin(q.reset_index(), "dom_cat", "usd_fav", n_sample)
    pick["cohort"] = "sample"
    sw = pd.read_parquet(f"{DATA}/prior/seed_winners.parquet")
    sw = sw[(sw.initial_value > 0)]
    sw["mult"] = sw.final_value / sw.initial_value
    sd = sw[(sw.mult <= 1.25) & (sw.mult > 1.0)]
    catcol = "category" if "category" in sd.columns else None
    s = sd.groupby("user_id").agg(seed_pnl=("pnl", "sum"), seed_n=("pnl", "size"), seed_cat=(catcol, "first") if catcol else ("pnl", "size")).reset_index()
    s = s[~s.user_id.isin(set(pick.wallet.astype(str)))]
    seed = round_robin(s, "seed_cat", "seed_pnl", n_seed).rename(columns={"user_id": "wallet"})
    seed["cohort"] = "seed"
    print("qualifying sample wallets:", len(q), "of", len(w), "| picked", len(pick), pick.dom_cat.value_counts().to_dict())
    print("seed candidates:", len(s), "| picked", len(seed))
    funnel = pd.DataFrame([dict(step="wallets_with_any_fav_buy", n=len(w)), dict(step="events>=8", n=int((w.n_events_fav >= 8).sum())),
                           dict(step="+usd_fav>=10k", n=int(((w.n_events_fav >= 8) & (w.usd_fav >= 1e4)).sum())),
                           dict(step="+focus>=0.5", n=int(((w.n_events_fav >= 8) & (w.usd_fav >= 1e4) & (w.focus >= .5)).sum())),
                           dict(step="+two_sided<=0.2&sell_ratio<=0.5 (qualifying)", n=len(q)), dict(step="picked_sample", n=len(pick)),
                           dict(step="seed_candidates(mult<=1.25)", n=len(s)), dict(step="picked_seed", n=len(seed))])
    funnel.to_csv(f"{OUT}/stage2/wallet_selection_funnel.csv", index=False)
    pd.concat([pick, seed]).to_csv(f"{OUT}/stage2/wallet_selection.csv", index=False, float_format="%.6g")
    open(f"{DATA}/wallets_sample.txt", "w").write("\n".join(pick.wallet.astype(str)) + "\n")
    open(f"{DATA}/wallets_seed.txt", "w").write("\n".join(seed.wallet.astype(str)) + "\n")
    print(pick[["usd_fav", "n_events_fav", "focus", "maker_share", "two_sided", "sell_ratio"]].describe().round(2).to_string())


if __name__ == "__main__":
    main()
