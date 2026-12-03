# Step 0 — Live Polymarket book / midpoint + external-signal recorder

**Read-only.** Public query endpoints only (Gamma metadata, CLOB `POST /books`, aviationweather.gov, Open-Meteo,
Deribit public, Binance public). No wallet, key, signer or order route exists anywhere in `src/longshot`.

| | |
|---|---|
| Code | `src/longshot/recorder/{main,universe,external,store,read}.py` |
| Config | `experiments/00_live_book_recorder/config.json` |
| Service | `longshot-recorder.service` (systemd **system** unit on `research-server`; root has no lingering user session, so a system unit is the resilient equivalent of the requested user service). `Restart=always`, `Nice=15`, `CPUQuota=60%`, `MemoryMax=1G` |
| Data | `research-server:/srv/longshot-data/recorder/{stream}/YYYY-MM-DD/HH.jsonl.zst` (never synced to the laptop) |
| Logs | `/srv/longshot-data/recorder/recorder.log` (rotating 10 MB × 5) + `journalctl -u longshot-recorder`; `status.json` refreshed every minute |
| Disk guard | writes are dropped (and counted in `status.json → streams.*.dropped`) when free disk < 5 GB — the host is a shared production box at ~91% disk |

## What is recorded

| Stream | Cadence | Content |
|---|---|---|
| `books_weather` | 5 min; **2 min** while the city's local observation day is in progress (endDate −12h … +18h) | every bin (YES token) of every open daily-temperature ladder: top-10 bid/ask levels, mid, spread, last trade price, level counts, book hash |
| `books_crypto` | 5 min | binary crypto price targets (`hit-price` = TOUCH, `multi-strikes` = TERMINAL), ≤35d to scheduled end, crypto assets only; `up-or-down`/5m/15m/hourly/4h and NegRisk brackets excluded |
| `books_sports` | 5 min | binary moneylines with game start in (−4h, +7d), a side priced 8–32¢, Gamma liquidity ≥ $500, top 600 by liquidity |
| `books_deadline` | 5 min | non-recurring binaries with scheduled `endDate` ≤72h ahead, volume ≥ 5k, a side priced 1–30¢ |
| `books_favorites` | 5 min | **Track A.** Favorite-side token of up to 1,500 markets admitted when one outcome is priced 80–99.5¢ (≥ 10k shares volume, accepting orders), round-robin across categories with near-term scheduled ends first. Tracking is **sticky**: a market stays recorded until it resolves, even if the favorite collapses (no left-tail censoring). Same row format: top-10 levels, spread, depth |
| `meta_favorites` | at admission | Gamma row + `fav_index`, `fav_price`, `token_rec`, category, UMA bond / liveness, holding-rewards and combo flags |
| `resolution` | 10 min poll, row on change | **Track A.** One row per observed lifecycle change of a tracked favorite (UMA `proposed` / `disputed` / `resolved`, `closed`, `closedTime`, final prices, `fav_won`) next to the scheduled `endDate` → pre-end hold vs settlement lag, at ≤ 10-minute resolution |
| `meta` | on first sight + every 6h | flattened Gamma market row (ids, tokens, scheduled `endDate`, fee schedule, tick, volume, tags, station, payoff type) |
| `metar` / `stations` | 5 min | raw METAR/SPECI text (T-group tenths preserved) for every settlement station parsed from the ladder descriptions |
| `ensembles` | 3 h | Open-Meteo ensemble members (ECMWF IFS 0.25, GEFS 0.25, ICON) + deterministic ECMWF/GFS/ICON/NBM/HRRR hourly 2 m temperature per station |
| `spot` | 5 min | Binance best bid/ask for 12 assets |
| `deribit` | 15 min | index prices, BTC/ETH DVOL, full option mark-IV surface (BTC, ETH, USDC-settled alts) |
| `sharp_odds` | 15 min | Pinnacle + Betfair-Exchange h2h odds via The Odds API — **inactive until `ODDS_API_KEY` is provided** (see below) |

Book rows are written only when the book hash changes; each snapshot writes a `{"k":"snap"}` header (polled /
returned / changed / missing), and the first snapshot of every hourly file is a full rewrite, so
`longshot.recorder.read.snapshots()` reconstructs the exact state at every 5-minute tick by forward-fill.
The recorded universe is a deliberate **superset** of each sleeve's tradable band; the Phase 4 gates (price band,
≥10k share volume, depth within 2¢, horizon vs scheduled `endDate`) are applied at analysis time.

Trade prints are **not** polled live: the Data API v2 trade tape is permanent, so prints are backfilled per
market at analysis time and joined to the recorded books (that pairing is what gives queue-aware fill simulation
and 1h/6h/24h CLV). Only books and external signals are ephemeral, so only they are recorded.

## Operate

```bash
ssh research-server systemctl status longshot-recorder          # state
ssh research-server cat /srv/longshot-data/recorder/status.json  # per-task ok/err counters, stream bytes
ssh research-server 'cd /srv/longshot && .venv/bin/python experiments/00_live_book_recorder/health.py'   # coverage report
./scripts/sync.sh push && ssh research-server systemctl restart longshot-recorder   # deploy a code/config change
ssh research-server '.venv/bin/python -m longshot.recorder.main --config <cfg> --once'  # smoke test (use a temp data_dir)
```

Enable sharp sportsbook odds (needed for E4a): create `/srv/longshot-data/recorder.env` containing
`ODDS_API_KEY=<key>` (chmod 600), optionally set `"odds_sport_keys": [...]` in `config.json` to control request
volume, then restart the service.

## Verification done at deployment (2026-12-03)

- 23 unit tests pass on the server venv (`pytest`), incl. best-first level ordering and multi-frame stream round-trip.
- `--once` smoke test: all tasks succeeded; 2,542 weather / 777 crypto / 358 sports tokens returned by `POST /books`.
- Service active with 0 restarts; first health report in `results/`.

## Known limits

- Top-10 levels only (blueprint spec); depth beyond level 10 is summarised by level counts `nb`/`na`.
- A delisted token can be forward-filled for up to one hour (until the next full snapshot).
- Hong Kong ladders settle on HK Observatory data (no ICAO) → books are recorded, METAR/ensembles are not.
- Open-Meteo free tier is rate-limited and for non-commercial use; a paid plan is needed before any production use.
- Disk: budget ≈ 50–150 MB/day. The 5 GB free-disk guard will pause recording before the host is endangered;
  watch `dropped` in `status.json`. A dedicated volume is recommended for the 4–6 week shadow run.

## Track A extension (2026-12-03)

Code: `src/longshot/recorder/favorites.py` (pure selection / state logic, unit-tested in
`tests/test_favorites_recorder.py`) and three isolated tasks in `main.py` (`fav_universe`, `books_favorites`,
`resolution`); a failure in any of them cannot stop the Cycle 1 streams. Config block `"favorites"` in `config.json`.
The sticky set and last lifecycle states persist in `favorites_sticky.json` across restarts.
Deployed with one service restart at 12:51 UTC after the 12:02 UTC `ensembles` run was confirmed on disk.

Known limits: resolution timestamps are observation times (10-minute polling), not on-chain events; on-chain
redemption is available from the resolved state, so "redemption delay" is bounded by the same resolution; the 1,500
cap admits new markets only as tracked ones resolve.

**Disk warning (2026-12-03):** free space on the shared host fell from 9.4 GB to under 6 GB during the day, driven by
another tenant's database and data archive on the same host (Track A data is ~0.9 GB). The recorder's 5 GB
guard will start dropping rows (all streams, including Cycle 1) if this continues; check `status.json → streams.*.dropped`.

**Recorder gap (2026-12-03, ~14:07–14:17 UTC):** free disk dipped below the 5 GB guard while Track A tables were being
regenerated on the same host; 14,314 rows were dropped across all streams (two 5-minute book snapshots per sleeve, one
Deribit surface, two resolution rows). Recording resumed by itself. Follow-up fix: the resolution tracker now advances
a market's lifecycle state only after its row is actually written (`test_resolution_state_not_advanced_when_write_is_dropped`),
so a dropped change is re-emitted on the next poll. Also fixed the same day: book change-detection is now per sleeve
(`test_book_hash_state_is_per_sleeve`); between 12:51 and 14:00 UTC a token recorded by two sleeves could miss a
changed-book row in one of them until the next hourly full rewrite.

**Shut down 2026-12-03:** service stopped, disabled and its unit deleted; `/srv/longshot-data/recorder` deleted with the rest of the server footprint. No recorded book data was kept.
