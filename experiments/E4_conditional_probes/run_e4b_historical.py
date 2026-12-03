"""E4b historical tape replay of the pre-deadline capitulation overlay (Sleeve C2). Shadow bids only.

Stages (resumable):  trades -> report
  python experiments/E4_conditional_probes/run_e4b_historical.py trades
  python experiments/E4_conditional_probes/run_e4b_historical.py report
Data: /srv/longshot-data/e4/ (raw, server only). Tables: experiments/E4_conditional_probes/results/.
"""
import glob
import os
import sys

import pandas as pd

from longshot import shadow, stats
from longshot.probes import deadline as D

DATA = os.environ.get("LONGSHOT_E4_DATA", "/srv/longshot-data/e4")
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(RES, exist_ok=True)


def load(pattern):
    fs = sorted(glob.glob(os.path.join(DATA, pattern)))
    return pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True) if fs else pd.DataFrame()


def main(stage):
    c = D.candidates(os.path.join(DATA, "markets_cat.parquet"))
    print("candidate markets", len(c), flush=True)
    if stage == "trades":
        D.pull_trades(c, os.path.join(DATA, "trades"))
        return
    trades = load("trades/trades_*.parquet")
    prices = D.prices_from_trades(trades, c)
    entries = D.find_entries(c, prices)
    entries.to_parquet(os.path.join(DATA, "entries.parquet"))
    print("entries", len(entries), "triggered", int(entries.triggered.sum()),
          "markets w/ prices", prices.condition_id.nunique(), flush=True)
    cov = pd.DataFrame([dict(candidates=len(c), with_prices=prices.condition_id.nunique(),
                             entry_rows=len(entries), triggered_rows=int(entries.triggered.sum()),
                             triggered_markets=entries[entries.triggered].condition_id.nunique(),
                             control_rows=int((~entries.triggered).sum()),
                             markets_with_trades=trades.condition_id.nunique(), trade_rows=len(trades))])
    cov.to_csv(os.path.join(RES, "e4b_coverage.csv"), index=False)
    print(cov.T.to_string())
    tabs, fills = [], []
    sp = D.side_prints(trades, c)
    for cancel in (6.0, 0.0):
        for fill in ("through", "touch"):
            sim = D.simulate(entries, trades, cancel_lead_h=cancel, fill=fill)
            # adverse selection: outcome of filled vs all posted bids (equal-weighted hit rate vs bid price)
            a = sim.groupby(["triggered", "rule", "period"]).apply(lambda g: pd.Series(dict(
                posted=len(g), filled=int(g.filled.sum()), fill_rate=g.filled.mean(), avg_bid=g.price.mean(),
                hit_all_posted=g.won.mean(), hit_filled=g[g.filled].won.mean() if g.filled.any() else float("nan"),
                breakeven_hit=g[g.filled].price.mean() if g.filled.any() else float("nan"))),
                include_groups=False).reset_index()
            a["cancel_lead_h"], a["fill"] = cancel, fill
            fills.append(a)
            b = sim[sim.filled]
            if cancel == 6.0 and fill == "through":
                b.to_parquet(os.path.join(DATA, "bets_baseline.parquet"))
                bc = shadow.tape_clv(b, sp)
                pd.concat([shadow.tape_clv_summary(bc, by).assign(group="+".join(by)) for by in
                           (["triggered", "period"], ["triggered", "rule", "period"])], ignore_index=True
                          ).to_csv(os.path.join(RES, "e4b_tape_clv_proxy.csv"), index=False)
            for by in (["triggered", "rule"], ["triggered", "rule", "period"], ["triggered", "period"],
                       ["triggered", "category"], ["triggered", "lead_h"]):
                t = stats.summarize_by(b, by)
                t.insert(0, "group", "+".join(by))
                t["cancel_lead_h"], t["fill"] = cancel, fill
                tabs.append(t)
    pd.concat(fills, ignore_index=True).to_csv(os.path.join(RES, "e4b_fill_adverse_selection.csv"), index=False)
    out = pd.concat(tabs, ignore_index=True)
    out.to_csv(os.path.join(RES, "e4b_roi_tables.csv"), index=False)
    pd.set_option("display.width", 250)
    show = out[(out.cancel_lead_h == 6.0) & (out.fill == "through") & out.group.isin(["triggered+rule+period", "triggered+period"])]
    print(show[["group", "triggered", "rule", "period", "n", "n_events", "n_tclusters", "cost", "roi", "roi_lo",
                "roi_hi", "p_pos", "hit", "breakeven", "hit_edge", "hit_edge_lo", "hit_edge_hi", "p_hit_edge_pos",
                "n_win_events", "eff_win_events", "top3_win_share"]].round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "report")
