"""Recorder health + coverage report. Run on research-server:
    /srv/longshot/.venv/bin/python experiments/00_live_book_recorder/health.py [YYYY-MM-DD]
Writes results/health_<date>.md (compact) next to this file.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

from longshot.recorder import read

day = sys.argv[1] if len(sys.argv) > 1 else time.strftime("%Y-%m-%d", time.gmtime())
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(RES, exist_ok=True)
L = [f"# Recorder health — {day} (UTC)", ""]
st = json.load(open(os.path.join(read.ROOT, "status.json")))
L += [f"- status age: {int(time.time() - st['t'])}s, disk_ok={st['disk_ok']}, universe={st['universe']}, stations={st['stations']}",
      "- task errors: " + json.dumps({k: v.get('err', 0) for k, v in st['tasks'].items() if v.get('err')}), ""]
meta = read.meta(start=day, end=day)
if meta.empty:
    meta = read.meta()
tok2 = meta.set_index("token_yes")
L += ["## Book snapshots", "", "| sleeve | snapshots | median gap s | max gap s | tokens | rows | changed % | median spread | median bid $ ≤2c | median ask $ ≤2c |", "|---|---|---|---|---|---|---|---|---|---|"]
for sleeve in ("weather", "crypto", "sports", "deadline"):
    s = read.snapshots(sleeve, start=day, end=day)
    if s.empty:
        L.append(f"| {sleeve} | 0 | | | | | | | | |")
        continue
    ts = np.sort(s.t.unique())
    gaps = np.diff(ts) / 1000 if len(ts) > 1 else np.array([np.nan])
    two = s.dropna(subset=["mid"])
    L.append(f"| {sleeve} | {len(ts)} | {np.nanmedian(gaps):.0f} | {np.nanmax(gaps):.0f} | {s.token.nunique()} | {len(s)} | "
             f"{100 * (s.t == s.t_book).mean():.1f} | {two.spread.median():.3f} | {two.bid_usd_2c.median():.0f} | {two.ask_usd_2c.median():.0f} |")
L += ["", "## External streams", "", "| stream | rows | first | last |", "|---|---|---|---|"]
for stream in ("metar", "ensembles", "spot", "deribit", "sharp_odds", "meta", "stations"):
    n, t0, t1 = 0, None, None
    for r in read.rows(stream, start=day, end=day):
        n += 1
        t0 = r["t"] if t0 is None else t0
        t1 = r["t"]
    f = lambda x: time.strftime("%H:%M:%S", time.gmtime(x / 1000)) if x else ""
    L.append(f"| {stream} | {n} | {f(t0)} | {f(t1)} |")
open(os.path.join(RES, f"health_{day}.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
