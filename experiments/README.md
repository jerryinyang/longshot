# Long-Shot `FV-PTB` — Phase 5 experiments

Read-only / simulation / shadow-tracking only. No order routing, keys or capital anywhere in this repo.

| Dir | What | Status (2026-12-03) | Findings |
|---|---|---|---|
| `00_live_book_recorder/` | Live Polymarket books + external signals on `research-server` (systemd); since 2026-12-03 also 80–99.5¢ favorite books + UMA resolution latency | **Stopped and removed 2026-12-03** (research closed; recorded data deleted) | `README.md` |
| `E1_weather_replay/` | Sleeve A historical replay | Done on 25% outcome-blind subset | `FINDINGS.md` — **not advancing**: engine loses to market price (taker rows superseded by the causal-gate erratum) |
| `E2_crypto_barrier_replay/` | Sleeve B all-regime replay | Done, full universe | `FINDINGS.md` — **hold**: edge ≈ zero |
| `E3_execution_exit_mc/` | Sweeps + 10k-path correlated MC | Done (tape replay) | `FINDINGS.md` — flat surfaces; survival passes via caps |
| `A1_yield_engine_replay/` | Track A Model A1: causal 90–99.5¢ favorite replay + 10k-path left-tail stress MC | Done (tape replay) | `FINDINGS.md` — **hold**: ≥10% hurdle not met; passive entry adversely selected |
| `A2_synthetic_ladder_replay/` | Track A Model A2: sequential rolling ladders over A1 legs | Done | `FINDINGS.md` — **not advancing**: ladder EV = leg EV, too many legs for 3×–20× |
| `E4_conditional_probes/` | C1 sharp sports, C2 pre-deadline | E4b done; E4a blocked on odds key | `FINDINGS.md` — C2 edge gone post-April 2026 |

Layout: reproducible code in `src/longshot/`, runners + compact tables (`results/`) + findings here, raw data
only on `research-server:/srv/longshot-data/`. `scripts/sync.sh push|pull` syncs code up and compact results down.
Tests: `ssh research-server 'cd /srv/longshot && .venv/bin/python -m pytest -q'` (local Python 3.15 has no wheels).

Metric convention (user instruction 2026-12-03): ex-top-3-events/weeks ROI is a diagnostic column only.
Robustness is judged on hit edge (hit rate − break-even, clustered CI), bootstrap P(ROI>0), winner breadth,
calibration vs mid, and CLV (tape proxy historically; mid-based from the recorder).

**Closed 2026-12-03:** all longshot code, data and the recorder service were removed from `research-server`. `scripts/sync.sh` and the server commands in these folders no longer have a target.
