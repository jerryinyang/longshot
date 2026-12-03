# Long-Shot Strategy Research Run (`80a0013ffc`)

> **Status:** Research Phase Complete & Methodologically Remediated (Stage 1 Literature Audit + Stage 2 Polymarket Empirical Pipeline + Cross-Stage Synthesis).  
> **Containment & Reproducibility:** All scripts, cached data (`458 MB`), literature deliverables, empirical registries, and synthesis reports are self-contained inside this directory. Zero third-party Python packages are required to reproduce the Stage 2 pipeline (Python 3.9+ stdlib only).

---

## 1. Executive Summary of Verified Findings

- **Outcome-Agnostic Baseline (`ORGANIC_FLOW`, `87` Non-Leaderboard Wallets):** Across **`1,120` clean resolved directional long-shot positions** (`875` canonical events, **`$303,030` staked**), unselected long-shot buying loses **`-37.0%` ROI** (event-clustered 90% CI `[-70.3%, +13.5%]`, Leave-Top-1-Out `-54.9%`; multi-event `ev >= 6` = **`-38.3%`**). **Every category is negative EV unconditionally** in organic flow (`Crypto`: `-67.3%`, `Politics`: `-56.7%`, `Sports`: `-37.5%`, `Weather`: `-32.8%`, `Econ/Fin`: `-26.2%`, `Culture/Tech`: `-3.7%`).
- **Leaderboard Survivorship Spread (`LEADERBOARD`, `140` Round-Robin Wallets Across All 9 Categories):** PNL-seeded wallets (`882` clean positions, `589` canonical events, **`$2,734,962` staked**) show `+63.0%` overall ROI (`+65.1%` multi-event) — a **+100 percentage-point survivorship gap** vs. organic flow — yet even this survivor-selected pool has 90% CIs crossing zero (`[-12.4%, +145.9%]` all-clean; `[-33.8%, +159.5%]` multi-event) and flips to **`-19.9%` on Leave-Top-2-Out** (multi-event).
- **Exit-Mode Endogeneity Corrected (`SETTLEMENT_CASHOUT` vs. `CONVEXITY_SWING`):** Separating pre-settlement cash-outs of already-won bets (`exit_vwap >= 0.85`, `+584.7%` combined ROI, `100%` win rate) from genuine intermediate swings (`exit_vwap < 0.85`) reveals that **unselected true `CONVEXITY_SWING` is negative EV in both cohorts** (`-8.9%` organic, `-14.6%` leaderboard), though it cuts organic drag by 52pp vs. `HOLD_EQUIVALENT` (`-60.5%`).
- **Where Credible, Repeatable Positive Expectancy Actually Survives:**
  1. **Quantitative Weather Ensemble Specialists (Replicated Outside Leaderboard):** `trader-08c288` (`LB`, `48` canonical events, **`+93.8%` ROI**, 90% CI **`[+18.4%, +158.1%]`**, `L1O = +66.1%`) is independently replicated in `ORGANIC_FLOW` by `trader-f2109c` (`44` canonical events, **`+28.1%` ROI**, `L1O = +12.0%`, `+39.1%` in Weather), with both profiting on genuine intermediate swings (`+133.0%` and `+115.2%`) alongside hold-equivalent model selection.
  2. **Low-Attention Niche Markets (`Culture/Tech`):** The sole `LEADERBOARD` category with 90% CI strictly above zero (`+97.5%`, CI `[+5.4%, +221.1%]`, `L1O = +56.5%`, `L2O = +34.9%`, e.g., non-truncated `trader-42b0a2` `+501.9%`) and the least negative `ORGANIC_FLOW` category (`-3.7%`).
  3. **Behavioral Myths Corrected:** Positive `sizing_beta > 0` appears in `78.3%` of `Tier D` losers (`90.9%` of organic losers), and multi-hour laddering is identical across winners (`26.7%`) and losers (`26.3%`). Direct `/v2/trades?taker_only=true` attribution shows a modest maker tilt (`36.0%` vs `23.6%` median USDC maker share), while archived CLOB `prices-history` covers only `4%–12%` of settled tokens (leaving H6 inconclusive until live orderbook logging in Phase 5).

---

## 2. Output Index

### Stage 1: Academic & Domain Literature Review (`stage1_literature/`)
- [annotated_literature_matrix.md](file://research/80a0013ffc/stage1_literature/annotated_literature_matrix.md) — `32` entries across Pillars A–D (`31` API-verified via OpenAlex/arXiv + `1` explicitly tagged secondary practitioner reference), matched 1-to-1 with the verification index.
- [mechanism_taxonomy.md](file://research/80a0013ffc/stage1_literature/mechanism_taxonomy.md) — Explicit separation of 6 Negative-EV Traps (`T1–T6`) vs. 6 Candidate Positive-EV Regimes (`P1–P6`).
- [hypothesis_and_feature_seeds.md](file://research/80a0013ffc/stage1_literature/hypothesis_and_feature_seeds.md) — 8 testable empirical hypotheses (`H1–H8`) and remediated Tier 1/Tier 2 feature definitions.

### Stage 2: Polymarket Empirical Analysis & Reverse-Engineering (`stage2_polymarket/`)
- [data_methodology_spec.md](file://research/80a0013ffc/stage2_polymarket/data_methodology_spec.md) — Public API architecture (Data API v2, batch Gamma `condition_ids`, CLOB resolution), round-robin category coverage, truncation audit (`492,305` records across `227` wallets), and symmetric filtering rules.
- [classification_rubric.md](file://research/80a0013ffc/stage2_polymarket/classification_rubric.md) — Cohort-separated (`ORGANIC_FLOW` vs. `LEADERBOARD`) cross-cuts across band, 4-way exit mode, category, ex-ante horizon, and side with `n_boot = 2,000` 90% CIs and `L1O`/`L2O`/`DW1` sensitivity.
- [candidate_registry.md](file://research/80a0013ffc/stage2_polymarket/candidate_registry.md) — Ranked registry of `17` multi-event positive-EV specialists (`12` LB + `5` ORG), `8` selective low-breadth case studies (explicitly flagged), and `8` `Tier D` negative-EV controls (`4` LB + `4` ORG).
- [reverse_engineering_dossiers.md](file://research/80a0013ffc/stage2_polymarket/reverse_engineering_dossiers.md) — Population sizing-beta, entry-span, maker/taker, and CLV coverage audits + 5 verified Strategy Archetypes with direct winner-vs-loser contrasts.

### Cross-Stage Synthesis (`synthesis/`)
- [cross_stage_synthesis.md](file://research/80a0013ffc/synthesis/cross_stage_synthesis.md) — Conditional exploratory advancement verdict, honest `H1–H8` scorecard, 3 grounded Phase 4/5 candidate theses, and mandatory Phase 5 verification gaps.

### Scripts & Regenerated Data (`scripts/` & `data/`)
- [stage2_ingest.py](file://research/80a0013ffc/scripts/stage2_ingest.py) — Round-robin 11-slice leaderboard + expanded organic flow ingestion, 5-page `v2/activity` with truncation metadata, batch Gamma `condition_ids` lookup.
- [stage2_resolve_markets.py](file://research/80a0013ffc/scripts/stage2_resolve_markets.py) — Authoritative CLOB `tokens[].winner` and official tag enrichment for all `8,380` active long-shot markets.
- [stage2_classify.py](file://research/80a0013ffc/scripts/stage2_classify.py) — Symmetric filtering, ex-ante `endDate` clock, 4-way exit modes, canonical event clustering, cohort-separated `n_boot = 2,000` CIs & leave-k-out sensitivity.
- [stage2_reverse_engineer.py](file://research/80a0013ffc/scripts/stage2_reverse_engineer.py) — Full-population `sizing_beta` (`n >= 5`) & entry-span audits, direct `/v2/trades?taker_only=true` maker/taker attribution, transparent CLV/MFE coverage, and `33` dossiers.
- Machine-readable outputs in `data/`: [wallet_ingest_meta.json](file://research/80a0013ffc/data/wallet_ingest_meta.json), [candidate_registry.csv](file://research/80a0013ffc/data/candidate_registry.csv), [account_summary.json](file://research/80a0013ffc/data/account_summary.json), [cross_cuts.json](file://research/80a0013ffc/data/cross_cuts.json), [reverse_engineering_dossiers.json](file://research/80a0013ffc/data/reverse_engineering_dossiers.json), plus cached literature API responses (`arxiv_*.json`, `openalex_*.json`).

---

## 3. Reproduction Instructions

All Stage 2 scripts use Python 3 standard library only (`python3 >= 3.9`) and write strictly to `./data/` relative to this folder:

```bash
cd research/80a0013ffc
python3 scripts/stage2_ingest.py
python3 scripts/stage2_resolve_markets.py
python3 scripts/stage2_classify.py
python3 scripts/stage2_reverse_engineer.py
```
