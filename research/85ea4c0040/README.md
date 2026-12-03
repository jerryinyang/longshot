# Research run 85ea4c0040

Independent execution of the Research Phase in `docs/research/plan.md`: Stage 1 (literature),
Stage 2 (Polymarket empirical analysis and reverse-engineering) and a run-level cross-stage
synthesis. Everything this run produced is inside this folder. Data pulled 2026-12-03 (UTC).

Scoping defaults from plan section 9 were used as written: both hold-to-resolution and swing styles,
classified separately; provisional price bands (≤ 5c, 5–15c, 15–25c); large and high-expectancy
accounts first with a secondary small-specialist tier; all categories scanned; execution style left
open.

## Bottom line

1. **Buying long-shots as such loses money on Polymarket—and stratum-weighting makes it worse.**
   Sampled taker buys below 10c lost 28–96% unweighted (21–97% stratum-weighted) held to resolution.
   715 qualifying outcome-agnostic accounts lost **10.4% of $76.0M** (996 cohort accounts lost
   **16.2% of $104.0M**), and larger accounts did worse.
2. **Fewer than one qualifying account in eleven is robust directional once structural conversion
   accounts are removed:** **71 robust directional accounts out of 855 qualifying** (**8.7%** in
   the outcome-agnostic sample cohort, **6.4%** in winner-board seeds). They are predominantly
   passive (**89.2%** of sampled long-shot dollars bought passively vs **42.7%** for everyone else),
   small-stake (median $27), diversified (median 333 events), and exit-driven (median 14% held).
3. **Two families.** **42 flippers** (hold ≤ 25%) provide passive tick-level liquidity at 1–3c and
   resell at 1.1–1.5×, with no ability to pick winners (strictly pre-decision non-dust SELL-side 2×
   touch rates are 31–49%, strictly below 50% in every band). **21 holders** (hold > 50%) pick
   winners above price in specific niches and earn most of the dollars ($1.15M of $2.10M).
4. **Structure decides the sign.** Multi-outcome (NegRisk) long-shots lose −32% to −77% unweighted
   (−20% to −90% weighted) in every band. Binary 15–25c is +29% unweighted / +12% weighted (CIs
   spanning zero). More than 30 days to scheduled end is the worst horizon; 6–24 hours is best.
5. **Capacity is genuinely small—confirmed after uncensoring.** Re-pulling all 71 previously
   truncated non-MM accounts up to 400 pages uncensored 69 of 71: 51 turned out to be two-sided
   market makers, 13 had < 10% long-shot focus, only 3 reached robust directional (max PnL $10.3k,
   ROI 0.7–12%), and **zero large directional sports holders survived**. Exit-adjusted peak
   concurrent exposure across the 33 robust directional deep dives is **$0.6k–$64.8k** (median
   **$8.1k**).
6. **Three thesis directions clear the exploratory bar with explicit fragility caveats**:
   volatility-anchored crypto barrier tails (recalibrated for `0xab51c5`'s 93% `2026Q3` / 98.6%
   3-week concentration and ≤5c vs 10–25c mismatch); observable-state weather ladders (small-scale
   test bed; ROI compresses to 5.5% at $188k); passive tick liquidity with a strictly pre-`end_date`
   deadline-capitulation overlay (5-wallet single-operator cluster that decayed from 100% to 34% and
   stopped in April 2026).

Start with `synthesis/cross_stage_synthesis.md`, then `synthesis/candidate_model_theses.md`.

## Output index

### `stage1_literature/`
| File | Content |
|---|---|
| `literature_matrix.md`, `literature_matrix.csv` | Annotated matrix, **133 unique sources** (142 raw records deduplicated across 9 cross-pillar overlaps: 89 peer-reviewed, 31 working papers, 13 practitioner), tagged by pillar, tier, sign for a long-shot buyer, and `evidence_depth` (**33 full text**, **81 abstract**, **7 metadata**, **7 secondary**, **5 documentation**; `metadata_only` normalized to `metadata`) plus `local_pdf` audit |
| `mechanism_taxonomy.md` | 12 negative-EV traps and 12 candidate positive-EV regimes, with evidence grades |
| `hypotheses_and_features.md` | Hypotheses carried into Stage 2 (S1–S10 population, W1–W7 account), feature seeds, sizing and evaluation rules |
| `pillar_AB_notes.md`, `pillar_CD_notes.md` | Per-pillar synthesis notes, including sources sought but not verified |
| `pillar_AB_matrix.jsonl`, `pillar_CD_matrix.jsonl` | Raw per-pillar source records |
| `papers/` | 44 open-access PDFs (32 read in full text + 12 archived locally with abstract-level annotation, not inflated to `fulltext`) |

### `stage2_polymarket/`
| File | Content |
|---|---|
| `data_pipeline_methodology.md` | Sources, pipeline, bias controls, uncensoring & deduplication methodology, limitations |
| `classification_rubric.md` | Calibrated trade-level and account-level definitions, filters, grace-window diagnostic |
| `population_findings.md` | Long-shot economics (unweighted & stratum-weighted, event-clustered CIs, pre-decision non-dust MFE) |
| `candidate_registry.md` | Funnel, uncensoring audit, post-structural base rates, size × expectancy matrix, 37-wallet shortlist |
| `archetype_catalog.md` | Ten archetypes with fingerprints, trade lifecycles, fragility audits, capacity, replicability |
| `dossiers/` | **37** per-wallet deep dives (33 robust directional + 4 structural) |
| `tables/` | All CSV outputs; `registry_all.csv` (2,251 wallets), `registry_priority_verified.csv` (173), `registry_base_rates.csv`, `registry_grace_window_sensitivity.csv`, `registry_priority.md` |

### `synthesis/`
| File | Content |
|---|---|
| `cross_stage_synthesis.md` | Mechanism-by-mechanism map of literature to evidence, disagreements, gaps, confidence |
| `candidate_model_theses.md` | Three recalibrated thesis directions, one combined design, rejected directions, open questions |

### `scripts/`, `data/`
`scripts/` holds the numbered pipeline and the literature search helpers (`lit_ab/`, `lit_cd/`).
`data/raw/` holds API pulls (trades, wallet positions and stats, price paths, deep-dive activity,
API documentation snapshots, logs); `data/processed/` holds assembled tables.

## Reproduction

Requirements: Python 3.12, packages in `requirements.txt`, internet access. No API keys.

```bash
cd research/85ea4c0040
uv venv .venv --python 3.12 && uv pip install --python .venv/bin/python -r requirements.txt
P=.venv/bin/python

$P scripts/00_lit_matrix.py                         # deduplicate & merge literature matrices

$P scripts/01_markets.py                            # market universe (about 20 min)
$P scripts/04_sample.py                             # categories + stratified sample (fixed seed)
$P scripts/02_pull_market_data.py --list data/processed/sample_trades.txt --what trades --max-pages 150 --workers 8
$P scripts/06_build_trades.py                       # share-based cumvol_before + cumvol_usd_before
$P scripts/07_calibration.py                        # event-clustered unweighted & stratum-weighted ROI + pre-decision non-dust MFE
$P scripts/08_price_history.py 600
$P scripts/11_path_calibration.py

$P scripts/03_seeds.py                              # also writes candidates_seed.txt
$P scripts/10_sample_wallets.py 1200
$P scripts/05_pull_wallets.py --list data/processed/candidates_seed.txt   --max-pages 15 --workers 6
$P scripts/05_pull_wallets.py --list data/processed/candidates_sample.txt --max-pages 15 --workers 8
$P scripts/05_pull_wallets.py --list data/processed/truncated_non_mm.txt  --max-pages 400 --refetch-truncated --workers 8
$P scripts/09_wallet_registry.py                    # cross-status dedup, grace-window splits, registry
$P scripts/13_verify_priority.py --no-dossiers      # paginated structural counts + post-structural base rates
$P scripts/12_dossiers.py --max-pages 120 --refetch-truncated
$P scripts/13_verify_priority.py                    # dossier trade-level verification
$P scripts/14_summary_tables.py
$P scripts/15_registry_tables.py
```

All pull scripts cache and resume: re-running skips anything already on disk (unless
`--refetch-truncated` or `--force` is passed), so the analysis steps (00, 06, 07, 09, 11, 14, 15)
can be re-run offline against the shipped `data/`.

Notes for exact replication:
- `data/processed/candidates_sample.txt` (1,240 wallets) is the union of two selection passes: 671
  wallets chosen when 996 of the 2,808 markets had been pulled, and the top 1,200 from the full
  sample.
- `data/processed/candidates_seed.txt` (1,109 wallets) was written at pull time from live winner
  boards; re-running step 03 against live boards will reflect newer markets.
- `data/processed/truncated_non_mm.txt` (71 wallets) records the exact non-MM wallets uncensored in
  the 400-page re-pull pass.
- Bootstrap seeds are fixed in each script.

## Method in brief

- **Universe:** 497,023 resolved markets, end date ≥ 2025-06-01, Gamma share volume ≥ 10,000 ($87.3B).
- **Trade sample:** 2,808 markets (2,804 markets / 2,292 events after ≥ 10,000 share-volume filter;
  91.0% of BUY fills), 12 categories × 6 volume tiers, 12.46M wallet-side fills, 643k wallets,
  event-clustered bootstraps, both unweighted and stratum-weighted pooled calibration.
- **Wallets:** position histories of 2,251 wallets (1,240 sample, 1,011 seed-only), cross-status
  `(CLOSED, OPEN)` deduplicated (31,412 overlapping rows removed), with 69/71 truncated non-MM
  wallets fully uncensored up to 400 pages.
- **Filters before ranking:** two-sided holdings, inventory sellers, NegRisk bundles, post-decision
  and late entries (with explicit pre-`end_date` vs `0–24h` grace-window audit), dust, market-maker
  accounts, and fully paginated structural conversion/split accounts.
- **Deep dives:** 37 wallets with up to 120 pages of activity and taker feeds, fee-tolerant
  maker/taker matching, exit-adjusted concurrent capital, 3-hour price context, and trade-level
  position verification.

## Things a reader should know before relying on this

- **Key measurement fixes integrated into this run:**
  1. Horizons are measured strictly from ex-ante clocks (scheduled `end_date` or market age), never
     realised close time.
  2. Trade-sample volume filtering uses share/pair volume (`cumvol_before >= 10,000`, matching Gamma's
     unit rather than USD), recovering 441 markets; bootstraps cluster by `event_id`; and both
     unweighted and stratum-weighted pooled metrics are reported.
  3. Maximum favourable excursion (`ls_mfe_band_role.csv`) restricts future prints strictly to
     pre-decision (`ttd_h > 0`) and non-dust (`usd >= 10`) prints and reports SELL-side touch rates
     separately—showing all bands sit strictly below 50% for a 2× target.
  4. Cross-status `(CLOSED, OPEN)` position overlaps (31,412 rows) are deduplicated prior to
     computing `f_two_sided`, PnL, and ROI; `profile_pnl` NaNs are handled safely; structural
     verification paginates without a 1,000-row cap (`capped=0`) and feeds post-structural base
     rates directly into `registry_base_rates.csv`.
  5. Dossier maker/taker tagging uses fee-tolerant `(tx, token, side, price)` matching (fixing
     `0x530e6c` from 6% to 0% maker), tracks truncation on both feeds, and computes exit-adjusted
     peak concurrent capital.
- **Fragility findings:** Category-level positive returns are **not** confirmed by cohort realised
  PnL (negative in every category) and weaken sharply under stratum weighting (weather +97%/+87% ->
  +7%/−6%; `crypto_updown` +24%/+31% -> −31%/−31%). Flagship crypto barrier account `0xab51c5`
  earned 93% of PnL in `2026Q3` and 98.6% in three consecutive weeks; the five deadline-harvester
  accounts are one synchronized operator cluster that decayed (100% -> 34%) and stopped in April
  2026.
- Price-path tables use bucket prices that are often not executable in thin books; executed-trade
  tables are the primary evidence.
- Passive-entry economics are inferred from executed fills; no order-book snapshots were collected.
- On-chain events were read through the public activity index, not from Polygon logs directly.
- One literature half could not access SSRN full texts; affected sources are marked by
  `evidence_depth`, and unverified items are listed in the pillar notes.

## Isolation

This run read `docs/research/plan.md` and nothing else in the shared workspace. No sibling folder
under `research/` was listed, read or referenced.
