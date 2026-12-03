# E2 — Crypto Barrier All-Regime Volatility Replay (Sleeve B)

Read-only / simulation only. No keys, no order routes. Findings: [FINDINGS.md](FINDINGS.md). Tables: `results/*.csv`.

## Layout

| Path | Role |
| :--- | :--- |
| `src/longshot/crypto/parse.py` | Wording → `TOUCH` / `TERMINAL` parser, exclusion reasons, touch-window parsing |
| `src/longshot/crypto/universe.py` | Gamma pull of all closed `crypto-prices` events (no volume floor) |
| `src/longshot/crypto/prep.py` | Final in-scope universe + exclusion log |
| `src/longshot/crypto/refdata.py` | Binance 1m klines (resolution source), Deribit DVOL (BTC/ETH) |
| `src/longshot/crypto/trades.py` | Data API v2 taker trade tape per market (resumable shards) |
| `src/longshot/crypto/models.py` | Barrier/digital closed forms, Student-t first-passage table, HAR-RV |
| `src/longshot/crypto/build.py` | Point-in-time 12h decision panel (market × side), B1/B2/B3, resolution validation |
| `src/longshot/crypto/sim.py` | `simulate(params)` replay simulator (E3 entry point), `equity_curve` |
| `experiments/E2_crypto_barrier_replay/run_e2.py` | All result tables |
| `tests/test_crypto.py` | Parser + barrier math + no-lookahead tests |

Raw data stays on `research-server` under `/srv/longshot-data/e2/` (`universe*.parquet`, `ref/`, `trades/`, `panel.parquet`,
`candidates.parquet`, `validation.parquet`).

## Reproduce (on `research-server`, from `/srv/longshot`; everything niced)

```bash
PY="nice -n 19 ionice -c3 .venv/bin/python"
$PY -m longshot.crypto.universe --out /srv/longshot-data/e2            # ~3 min, 263k raw markets
$PY -m longshot.crypto.prep     --out /srv/longshot-data/e2            # in-scope universe + exclusions
$PY -m longshot.crypto.refdata  --symbols BTCUSDT,ETHUSDT,SOLUSDT,XRPUSDT,DOGEUSDT,BNBUSDT,LINKUSDT,ENAUSDT
$PY -m longshot.crypto.trades   --workers 4                             # ~1 h, resumable
$PY -m longshot.crypto.build                                            # panel + candidates + validation
$PY experiments/E2_crypto_barrier_replay/run_e2.py --draws 2000         # all tables -> results/
$PY -m pytest -q tests/test_crypto.py
```

Locally: `scripts/sync.sh push` before, `scripts/sync.sh pull` after (pulls `results/` only).

## `simulate(params)` contract (for E3)

```python
from longshot.crypto import simulate
bets = simulate({"model": "B3", "w": 0.25, "pool": "logodds", "tau_maker": 0.20, "delta_as": 0.01,
                 "delta_take": 0.05, "tau_take": 0.40, "exec_mode": "hybrid", "lam": 0.20,
                 "exit": "hold", "eps_exit": 0.03, "bankroll": 20000,
                 "caps": {"pos": 0.015, "event": 0.025, "week": 0.04, "portfolio": 0.35}})
```

Other params: `sizing` (`kelly`|`flat`), `flat_usd`, `p_lo`/`p_hi`, `min_h`/`max_h`, `min_shares`, `fill_rule`
(`through`|`touch`), `cap_frac`, `fee_override=(rate, exponent)`, `payoff`, `start`/`end`, `ultra_ratio`. A cap set to
`None` is disabled. One row per position; columns: `sleeve, market_id, side, event, gamma_event, tcluster, week,
quarter, asset, payoff, direction, strike, ts_entry, end_ts, ts_exit, price, p_model, p_mkt, p_shrunk, q_fair,
fee_rate, mode, won, shares, cost, f, pnl, exit_px, exit_mode, horizon_d, band`.

- `event` = canonical event = `asset|ISO settlement week` (all strikes/dailies of one asset settling in one week);
  `gamma_event` = Gamma event id (used for the Tier-2 cap); `tcluster` = `week` = ISO settlement week across all assets.
- `direction` = winning direction of the token actually held (`up`/`down`); `f` = cost / equity used for sizing;
  `q_fair` = `p_shrunk`.
- The panel is cached in-process after the first call (~1 s per call afterwards).
