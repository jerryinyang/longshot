"""Re-run the E1 execution-mode comparison after the causal taker-gate fix (anti-regression rule 3).
Writes results/taker_gate_fix.csv only; no other E1 result file is touched.
Run (server): .venv/bin/python experiments/E1_weather_replay/taker_gate_fix.py
"""
import os

import pandas as pd

from longshot import stats
from longshot.weather import sim

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
rows = []
for mode in ("passive", "hybrid", "taker"):
    df = sim.simulate(dict(exec_mode=mode))
    sent = df[df["mode"] == "taker"] if len(df) else df
    f = sim.filled(df) if len(df) else df
    for part, g in (("all", f), ("taker_fills", f[f["mode"] == "taker"]), ("passive_fills", f[f["mode"] == "passive"])):
        s = stats.summarize(g, n_draws=2000) if len(g) else dict(n=0)
        rows.append(dict(exec_mode=mode, part=part, taker_orders_sent=len(sent),
                         taker_orders_filled=int(sent.filled.sum()) if len(sent) else 0, **s))
out = pd.DataFrame(rows)
out.to_csv(os.path.join(RES, "taker_gate_fix.csv"), index=False, float_format="%.5g")
print(out.round(4).to_string(index=False))
