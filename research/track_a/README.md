# Track A — Almost-Surebets & Synthetic Long-Shot Parlays (research run, 2026-12-03)

Execution of `docs/research/plan_v2_pivot.md` v1.3. **Read-only / simulation / shadow-tracking only**: no order
routing, keys or capital anywhere. Every measured number in the Track A documents is read from a CSV by
`scripts/render_track_a.py`; `python3 scripts/render_track_a.py --check` re-derives all of them.

> **Closed 2026-12-03.** Research closed at the owner's request. Everything longshot-related was removed from
> `research-server`: the `longshot-recorder` service (stopped, disabled, unit deleted), `/srv/longshot` (code + venv) and
> `/srv/longshot-data` (Cycle 1 archives e1–e4, Track A data, and all recorded live books — not retained). The
> reproduce commands below therefore need a fresh server setup and fresh pulls. Local copies: code, compact tables,
> documents, and the raw wallet pulls in `data_offload/`.

## Bottom line

1. **A favorite premium exists at 90¢+, but it is small and domain-specific.** 90–99.5¢ buy fills earned
   +1.13% net per trade unweighted
   (CI -0.69% … +2.41%)
   and +1.81% stratum-weighted
   (CI +0.14% … +3.11%);
   80–85¢ lost -5.02%. Weather and crypto price favorites are
   negative; NegRisk and discrete-event markets carry the edge.
2. **Most of the left tail is avoidable ex ante.** Of $5.56M bought at ≥ 90¢ on eventual losers,
   86.2% is removed by four ex-ante rules (no weather/crypto price
   markets, ≥ 24h before the scheduled clock, 72h price stability, ≥ 10k shares traded). Oracle disputes and
   post-deadline resolution surprises are 13.9% +
   12.3% of loss dollars and sit almost entirely in purchases made
   after the scheduled end.
3. **A new participant cannot simply collect it.** In the causal replay a passive bid is adversely selected (ROI
   -0.74%); the selective taker version earns
   +2.04%
   (CI -3.09% … +4.17%)
   but fills 1.3% of wanted size, leaving a bankroll return of
   +1.6% a year — below risk-free. A 2× upset rate takes the median
   52-week return to +0.2%.
4. **Real favorite buyers confirm the scale.** Among 160
   outcome-agnostically selected directional favorite wallets, the median earns
   4.5% a year on peak capital;
   31.2% clear 10%. Post-outcome
   settlement-delay buying earns +0.24% per trade over
   3.4 days and is not loss-free.
5. **Synthetic parlays add nothing.** Ladder EV equals compounded leg EV; 3× needs
   27 straight wins on 95–97¢ legs. Native packaged combo long-shots under 5¢ returned
   -81.2%. No correlation edge above the vig was found.

**Verdict: Model A1 — HOLD (≥ 10% hurdle not met with statistical support). Model A2 — KILL as specified.**
The live recorder that was to supply shadow evidence was shut down at closure, so no further decision input is being collected.

## Index

| Path | Content |
|---|---|
| `stage1_literature/` | 93 verified sources (matrix `.csv`/`.md`), trap/regime taxonomy (T1–T16 / P1–P10), 21 hypotheses, `parlay_math.md` (script-generated). Produced by a delegated agent; its consistency check was re-run here and passes |
| `stage2_polymarket/findings.md` | Calibration (ROI + annualized yield, pre-end vs settlement lag), 90¢+ autopsy, exclusion rules, combo audit, cross-event correlation, wallet reverse-engineering |
| `stage2_polymarket/tables/` | All Stage 2 CSVs (`calibration.csv`, `autopsy_markets.csv`, `exclusion_rules.csv`, `wallet_registry.csv`, …) |
| `synthesis/model_spec_and_verdict.md` | Hypothesis → evidence map, Model A1 / A2 specifications, gates and verdict |
| `../../experiments/A1_yield_engine_replay/` | Causal replay + 10,000-path stress MC: `FINDINGS.md`, `results/` |
| `../../experiments/A2_synthetic_ladder_replay/` | Ladder replay: `FINDINGS.md`, `results/` |
| `../../experiments/00_live_book_recorder/` | Recorder, now with `books_favorites`, `meta_favorites`, `resolution` streams |
| `../../src/longshot/track_a/` | `prep, calib, features, autopsy, rules, combos, corr, wallets_select, pull, wallets, wallets_struct, replay, a2, stress` |

## Reproduce (server: `research-server`, `/srv/longshot`, raw data under `/srv/longshot-data/track_a/`)

```bash
./scripts/sync.sh push
P=.venv/bin/python
$P -m longshot.track_a.prep <85ea4c0040 trades.parquet>   # compact tape + markets
$P -m longshot.track_a.calib && $P -m longshot.track_a.features
$P -m longshot.track_a.autopsy && $P -m longshot.track_a.rules
$P -m longshot.track_a.pull trades --list $D/combo_cids.txt --out $D/combo_trades && $P -m longshot.track_a.combos
$P -m longshot.track_a.corr
$P -m longshot.track_a.wallets_select
$P -m longshot.track_a.pull positions --list $D/wallets_all.txt --out $D/wallet_positions --max-pages 400
$P -m longshot.track_a.wallets && $P -m longshot.track_a.wallets_struct
$P -m longshot.track_a.replay && $P -m longshot.track_a.a2 && $P -m longshot.track_a.stress
./scripts/sync.sh pull-track-a && python3 scripts/render_track_a.py && python3 scripts/render_track_a.py --check
```

## Anti-regression registry (plan §3) — how each rule is enforced

| # | Rule | Enforcement in Track A |
|---|---|---|
| 1 | Ex-ante scheduled clocks | `common.sched_ts` (gameStart for sports/esports, scheduled endDate otherwise) drives every stratum, gate and train/test split; realised `closedTime` is used only for lock-day accounting, split into pre-end and settlement lag (`common.lock_split`, unit-tested) |
| 2 | 100% symmetric filtering | Every exclusion is a time / structure / liquidity mask computed before `won` is read; exclusion counts split by outcome in `calibration_exclusions.csv`; exclusion-rule table reports winners' profit removed next to losers' loss removed |
| 3 | Causal `<= t0` gates vs `> t0` fills | E1 taker gate fixed (`weather/sim.py`, `tests/test_weather_causal.py`); Track A features read prints strictly before the fill (`features.py`); replay decides on `ts < t0`, fills on `ts > t0` (`tests/test_track_a_replay.py`) |
| 4 | Exit-mode endogeneity / unresolved asymmetry | Wallet positions: early exits at ≥ 85¢ (cash-outs) separated from < 85¢ stop-outs; only resolved positions, winners and losers alike; open / uncatalogued share reported |
| 5 | `(CLOSED, REDEEMABLE)` dedup without `status` | `wallets.load_positions` de-duplicates on (queried_wallet, proxy_wallet, token_id); outcomes from Gamma `winner_index` |
| 6 | Paginated structural checks | `wallets_struct.py` walks CONVERSION / SPLIT / MERGE to the end for every screen-passing wallet; structural accounts reported separately; cost definition verified against PnL identities |
| 7 | Gamma share-volume unit, both weightings | Liquidity floor is cumulative **shares** (`cumvol_sh`); every population table has unweighted and stratum-weighted rows |
| 8 | Uncensored, interleaved, exit-adjusted | 400-page cap with `truncated` flag (0 truncated); round-robin category interleave for sample and seed cohorts; capital released at actual exit / REDEEM time |
| 9 | Two-way cluster bootstrap, strictly-through fills, ex-top-3 diagnostic, prose-vs-CSV | `common.twoway_boot` (event × settlement week, 2,000 draws); passive fills need strictly-through flow (`replay.fills_after`); ex-top-3 column labelled DIAGNOSTIC and unused in verdicts; this renderer |
| 10 | Live book recorder extended | `books_favorites` / `meta_favorites` / `resolution` streams live on `research-server` since 2026-12-03 |

## Rulings made during execution (and what each costs if wrong)

1. **Base data = Cycle 1's 2,808-market stratified tape, not a new full-universe pull.** The server had ~2 GB of safe
   disk headroom. Cost if wrong: left-tail strata are thin (tens of losing markets), so CIs are wide.
2. **Scheduled clock for sports/esports = `gameStartTime`.** Cost: in-play entries are classed "after scheduled clock".
3. **Annualized yield reported with and without a 1-day lock floor.** Without it, minutes-long crypto up/down markets
   produce meaningless annualized figures.
4. **Train/test split at 2026-03-01 by entry time**; the category exclusion (weather, crypto) was motivated by the
   full-sample table, so it is not strictly out-of-sample (stated where used).
5. **Passive fills require strictly-through flow (touch weight 0)**; a 50% at-touch sensitivity is reported.
6. **Wallet cost = `avg_price × total_size`** after finding the API `total_cost_usdc` field is not entry cost.
7. **Autopsy classes are rule-based** (thresholds in `autopsy.py`), with the material non-sports rows read manually;
   no per-market manual relabelling was applied.
8. **Native RFQ combos could not be audited** (no public quote/fill feed); only packaged CLOB combos were.
9. **Recorder favorites capped at 1,500 sticky markets** to respect the shared host's disk.
11. **Raw wallet position pulls were moved off the server** to `research/track_a/data_offload/wallet_positions/`
    (397 MB, checksum-verified) when the shared host fell to 5.4 GB free, to keep the live recorder above its 5 GB
    guard. Re-running `wallets.py` needs them copied back (or re-pulled) to `$D/wallet_positions`.
12. **Final review fixes (one pass):** (a) the recorder's change-detection hash was shared across sleeves, so a token
    recorded by both a Cycle 1 sleeve and `favorites` could be skipped in one stream until the next hourly full
    rewrite — now keyed per sleeve (`test_book_hash_state_is_per_sleeve`). Rows written 12:51–14:00 UTC on 2026-12-03
    for the ~19 overlapping tokens may forward-fill a stale book for up to one hour. (b) `band_of` mis-banded float32
    prices exactly at 90¢ / 95¢ / 99.5¢ — fixed (`test_bands_float32_tape_prices`) and every band-dependent table,
    the A1 edge table, replay, ladders and stress MC were regenerated.
10. **E1 results were not regenerated** after the causal taker-gate fix; a separate before/after table was written
    (`experiments/E1_weather_replay/results/taker_gate_fix.csv`).
