# E1 — Sleeve A weather temperature-ladder historical replay

Read-only / simulation only. Code: `src/longshot/weather/`. Raw data stays on `research-server` under
`/srv/longshot-data/e1/`; compact tables are in `results/`; findings in `FINDINGS.md`.

## Reproduce (on research-server, from `/srv/longshot`, everything niced)

```bash
PY="nice -n 19 ionice -c3 /srv/longshot/.venv/bin/python"
$PY -m longshot.weather.universe            # Gamma: all closed weather events 2025-06-01..2026-12-03 -> markets_raw.parquet
$PY -m longshot.weather.ladders             # parse ladders/bins/rules/stations -> events, bins, stations, exclusions
$PY -m longshot.weather.pull_obs --what metar      # IEM ASOS raw METAR (routine + SPECI) per station, 2025-05-01..
$PY -m longshot.weather.pull_obs --what forecast   # Open-Meteo Previous-Runs API (GFS/ECMWF IFS/ICON, day-1..3 leads)
$PY -m longshot.weather.pull_trades --workers 4    # Data API v2 trade tape per event (resumable, random event order)
$PY -m longshot.weather.build train         # station-day features, walk-forward EMOS, truth-reconstruction validation
$PY -m longshot.weather.build cands         # tape -> candidates.parquet + tape.npz (all events whose tape is pulled)
$PY -m longshot.weather.run_e1 --draws 2000 # all result tables -> experiments/E1_weather_replay/results/
$PY -m pytest -q tests/test_weather.py
```

Locally: `scripts/sync.sh push` before, `scripts/sync.sh pull` after (pulls `results/` only).

## Modules

| File | Role |
| :--- | :--- |
| `universe.py` | Gamma pull of every bin of every resolved weather event (no volume floor). |
| `ladders.py` | Bin parsing, station / unit / resolution-rule family (`wu`, `noaa`, `metar`), local-day clocks, 10 synoptic regions. |
| `pull_obs.py` | IEM raw METAR archive (T-group tenths + body temp) and Open-Meteo previous-runs forecasts. |
| `pull_trades.py` | Per-event trade tape, taker/maker tagging, slim shards. |
| `model.py` | Truth reconstruction, point-in-time features, walk-forward EMOS, intraday running-max conditioning, ladder probabilities. |
| `build.py` | `train` and `cands` steps. |
| `sim.py` | `simulate(params) -> DataFrame` (E3 contract), tape-based passive / taker fills, joint Kelly, caps, exits. |
| `run_e1.py` | Calibration, ROI, adverse selection, exit policy, capacity curve, filter sensitivity, plateau preview. |

## `simulate(params)` contract (for E3)

`from longshot.weather.sim import simulate, filled, DEFAULTS`. One row per intended position (`filled` flags
passive bids that never filled; use `filled(df)` for PnL). Params (defaults = Phase-4 Sleeve A):
`w=0.325, pool=logodds|linear, tau_maker=0.20, delta_as=0.01, delta_take=0.06, tau_take=0.45,
exec_mode=passive|hybrid|taker, lam=0.175, exit=hold|cashout96|fv_overshoot|2x, eps_exit=None (=max(3pp,15%·p)),
bankroll=2500, caps={pos:0.01,event:0.02,cluster:0.04,open:0.35}, band=(0.06,0.24), max_bins=3,
min_vol=10000, min_ladder_usd=5000, leads=(42,30,18,12,9,6), participation=0.20, queue_haircut=0.5`.
Columns: `sleeve, event, event_id, tcluster (date|region), week, city, region, date, fam, lead_h, bin_order,
ts_entry, ts_fill, end_ts, price, p_model, p_mkt, p_shrunk, q_fair, fee_rate, mode, won, shares, cost, f, pnl,
exit_px, exit_mode, filled, want_shares, bankroll`. First call loads/caches the tape (~1–2 min); later calls
are seconds.
