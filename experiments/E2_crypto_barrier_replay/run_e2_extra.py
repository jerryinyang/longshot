"""E2 extra tables: hygiene rows for the Kelly/cap variants, horizon cut, RV-ranked quarters. SIMULATION ONLY."""
import os
import numpy as np
import pandas as pd
from longshot import stats
from longshot.crypto import sim
from longshot.crypto.refdata import load_klines

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
rows = []
for mdl in ("B1", "B2", "B3"):
    for nm, cp in {"tier1+2_only": dict(week=None), "week_3%": dict(week=0.03), "week_4% (spec)": dict(week=0.04),
                   "week_6%": dict(week=0.06)}.items():
        b = sim.simulate({**sim.DEFAULTS, "model": mdl, "caps": cp})
        rows.append(dict(model=mdl, caps=nm, **stats.summarize(b, n_draws=2000)))
pd.DataFrame(rows).rename(columns={"n_tclusters": "n_weeks"}).to_csv(os.path.join(RES, "cluster_cap_hygiene.csv"), index=False, float_format="%.5g")
rows = []
for mdl in ("B1", "B2", "B3"):
    b = sim.simulate({**sim.DEFAULTS, "model": mdl, "sizing": "flat"})
    b["hbin"] = pd.cut(b.horizon_d, [1, 2, 4, 7, 14, 28.01], right=False).astype(str)
    t = stats.summarize_by(b, ["hbin"], n_draws=2000)
    t.insert(0, "model", mdl)
    rows.append(t)
pd.concat(rows).rename(columns={"n_tclusters": "n_weeks"}).to_csv(os.path.join(RES, "strategy_by_horizon.csv"), index=False, float_format="%.5g")
rv = []
for sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"):
    k = load_klines(sim.DATA, sym)
    k = k[k.ts % 3600 == 3540]
    q = pd.to_datetime(k.ts, unit="s").dt.to_period("Q").astype(str)
    lr = np.log(k.close).diff()
    g = pd.DataFrame({"q": q, "lr": lr, "c": k.close}).groupby("q")
    t = pd.DataFrame({"rv_ann": g.lr.std() * np.sqrt(24 * 365), "ret": g.c.last() / g.c.first() - 1}).reset_index()
    t.insert(0, "symbol", sym)
    rv.append(t)
pd.concat(rv).to_csv(os.path.join(RES, "realized_vol_by_quarter.csv"), index=False, float_format="%.4g")
print("ok")
