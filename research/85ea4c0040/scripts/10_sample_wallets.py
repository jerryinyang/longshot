"""Stage 2 / step 10: outcome-agnostic wallet discovery from the sampled trades.

Reconstructs wallet x token positions from fills (buys, sells, net shares at resolution),
classifies long-shot positions and flags, and selects a candidate cohort WITHOUT looking at
outcomes (selection on activity only: breadth and stake of long-shot buying), which avoids
the lucky-winner selection built into leaderboard seeds.
Output: data/processed/sample_positions.parquet, candidates_sample.txt,
        stage2_polymarket/tables/sample_population_*.csv
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, PROC

TAB = os.path.join(ROOT, "stage2_polymarket", "tables"); os.makedirs(TAB, exist_ok=True)
t = pd.read_parquet(os.path.join(PROC, "trades.parquet"))
t["buy"] = t.side == "BUY"
t["bsz"], t["busd"] = t["size"].where(t.buy, 0), t.usd.where(t.buy, 0)
t["ssz"], t["susd"] = t["size"].where(~t.buy, 0), t.usd.where(~t.buy, 0)
t["mk_busd"] = t.busd.where(~t.is_taker, 0)
t["post_busd"] = t.busd.where(t.ttd_h <= 0, 0)
g = t.groupby(["proxy_wallet", "condition_id", "token_id"], sort=False)
pos = g.agg(bsz=("bsz", "sum"), busd=("busd", "sum"), ssz=("ssz", "sum"), susd=("susd", "sum"), mk_busd=("mk_busd", "sum"),
            post_busd=("post_busd", "sum"), fee=("fee_est", "sum"), n=("usd", "size"), first=("timestamp", "min"), last=("timestamp", "max"),
            won=("won", "first"), category=("category", "first"), neg_risk=("neg_risk", "first"), event_id=("event_id", "first"),
            closed=("closed_time_ts", "first"), weight=("weight", "first")).reset_index()
pos = pos[pos.bsz > 0]
pos["vwap"] = pos.busd / pos.bsz
pos["net"] = pos.bsz - pos.ssz
pos["f_inventory"] = pos.net < -0.02 * pos.bsz - 1          # sold more than bought: inventory from split/mint/conversion -> MM/arb
pos["pnl"] = pos.susd + pos.net.clip(lower=0) * pos.won - pos.busd - pos.fee
pos["hold_pnl"] = pos.bsz * pos.won - pos.busd - pos.fee
pos["sold_frac"] = (pos.ssz / pos.bsz).clip(upper=1)
nt = pos.groupby(["proxy_wallet", "condition_id"]).token_id.transform("nunique")
opp = pos.groupby(["proxy_wallet", "condition_id"]).busd.transform("sum") - pos.busd
pos["f_two_sided"] = (nt > 1) & (opp >= 0.5 * pos.busd)
pos["f_post"] = pos.post_busd > 0.5 * pos.busd
pos["is_ls"] = (pos.vwap <= 0.25) & (pos.busd >= 10)
pos["clean_ls"] = pos.is_ls & ~pos.f_inventory & ~pos.f_two_sided & ~pos.f_post
pos["exit_mode"] = np.select([pos.sold_frac < 0.1, pos.sold_frac >= 0.9], ["hold", "full_exit"], "partial")
pos["maker_frac"] = pos.mk_busd / pos.busd
pos.to_parquet(os.path.join(PROC, "sample_positions.parquet"))

ls = pos[pos.is_ls]
print("long-shot positions (>= $10):", len(ls), "wallets", ls.proxy_wallet.nunique(), f"stake ${ls.busd.sum()/1e6:.2f}M")
fl = pd.DataFrame({"share_of_positions": [ls.f_inventory.mean(), ls.f_two_sided.mean(), ls.f_post.mean(), ls.clean_ls.mean()],
                   "share_of_stake": [ls.busd[ls.f_inventory].sum() / ls.busd.sum(), ls.busd[ls.f_two_sided].sum() / ls.busd.sum(),
                                      ls.busd[ls.f_post].sum() / ls.busd.sum(), ls.busd[ls.clean_ls].sum() / ls.busd.sum()]},
                  index=["inventory_seller(MM/arb)", "two_sided(hedge/MM)", "post_decision", "clean_directional"])
fl.to_csv(os.path.join(TAB, "sample_population_filters.csv")); print(fl.round(3))
c = pos[pos.clean_ls]


def agg(d, by):
    rows = []
    for k, x in d.groupby(by):
        m = x.groupby("condition_id").agg(p=("pnl", "sum"), h=("hold_pnl", "sum"), u=("busd", "sum"))
        rows.append(dict(zip(by, k if isinstance(k, tuple) else (k,)), positions=len(x), wallets=x.proxy_wallet.nunique(), markets=len(m),
                         stake=x.busd.sum(), roi=x.pnl.sum() / x.busd.sum(), hold_roi=x.hold_pnl.sum() / x.busd.sum(),
                         pos_win_rate=(x.pnl > 0).mean(), median_stake=x.busd.median()))
    return pd.DataFrame(rows)


c = c.assign(band=pd.cut(c.vwap, [0, .05, .15, .25], labels=["ultra", "core", "near"]).astype(str),
             entry=np.where(c.maker_frac >= 0.5, "mostly_maker", "mostly_taker"),
             stake_tier=pd.cut(c.busd, [10, 100, 1000, 1e4, 1e9], labels=["$10-100", "$100-1k", "$1k-10k", ">$10k"], include_lowest=True).astype(str))
for by in (["exit_mode"], ["band", "exit_mode"], ["entry"], ["stake_tier"], ["category", "entry"]):
    a = agg(c, by); a.to_csv(os.path.join(TAB, "sample_population_" + "_".join(by) + ".csv"), index=False)
    with pd.option_context("display.width", 220, "display.float_format", "{:.3f}".format):
        print("\n", by); print(a.to_string(index=False))

# wallet-level activity (no outcome information used for selection)
w = c.groupby("proxy_wallet").agg(n=("busd", "size"), mkts=("condition_id", "nunique"), events=("event_id", "nunique"), stake=("busd", "sum"), pnl=("pnl", "sum"))
allpos = pos.groupby("proxy_wallet").agg(tot=("busd", "sum"), inv=("f_inventory", "mean"), two=("f_two_sided", "mean"))
w = w.join(allpos)
w["focus"] = w.stake / w.tot
sel = w[((w.events >= 4) | (w.stake >= 5000)) & (w.focus >= 0.15) & (w.inv < 0.2) & (w.two < 0.3) & (w.stake >= 500)]
sel = sel.sort_values("stake", ascending=False)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 700
sel.head(N).index.to_series().str.lower().to_csv(os.path.join(PROC, "candidates_sample.txt"), index=False, header=False)
print("\nwallets with clean LS:", len(w), "eligible:", len(sel), "selected:", min(N, len(sel)), f"sel stake ${sel.head(N).stake.sum()/1e6:.2f}M")
