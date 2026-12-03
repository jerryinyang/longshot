# E4 — Conditional probes (Sleeve C1 sharp sports, Sleeve C2 pre-deadline capitulation)

Shadow / simulation only. See `FINDINGS.md` for results.

| Probe | Code | Run (on `research-server`, `cd /srv/longshot`) |
|---|---|---|
| E4b historical tape replay | `src/longshot/probes/deadline.py`, `run_e4b_historical.py` | `.venv/bin/python experiments/E4_conditional_probes/run_e4b_historical.py trades` then `… report` |
| E4b live shadow | recorder stream `books_deadline` + `run_e4_live.py deadline` | `.venv/bin/python experiments/E4_conditional_probes/run_e4_live.py deadline` |
| E4a live (Polymarket side) | recorder stream `books_sports` + `run_e4_live.py sports` | `.venv/bin/python experiments/E4_conditional_probes/run_e4_live.py sports` |
| E4a sharp-book dislocations | `src/longshot/probes/sports.py` (Shin devig, name/time matcher) | needs `sharp_odds` stream → `ODDS_API_KEY` (see recorder README) |

Raw data: `/srv/longshot-data/e4/` (server only). Compact tables: `results/`.
