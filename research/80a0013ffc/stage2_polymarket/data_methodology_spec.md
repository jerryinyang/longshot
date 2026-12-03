# Stage 2: Data Pipeline & Methodology Specification

> **Workspace Containment:** All ingestion, resolution, classification, and reverse-engineering scripts and cached datasets reside strictly within this isolated research folder (`scripts/` and `data/`). Total cached footprint: **458 MB** (`425 MB` wallet activity histories + `33 MB` metadata/caches, well within reasonable local storage).

---

## 1. Public Data Layers & API Architecture

To prevent leaderboard survivorship distortion, missing-outcome selection bias, and feed-inferred role errors, the pipeline combines four public Polymarket API layers using self-contained Python 3.9+ standard-library scripts (zero third-party dependencies):

| Layer | Public Endpoint | Purpose in Pipeline | Key Methodological Notes |
| :--- | :--- | :--- | :--- |
| **Data API v2** | `https://data-api.polymarket.com/v2/leaderboard` | Multi-category, multi-period PNL-seeded discovery across all 11 slices (`OVERALL` ALL/MONTH/WEEK + `POLITICS`, `SPORTS`, `CRYPTO`, `ECONOMICS`, `WEATHER`, `CULTURE`, `TECH`, `FINANCE`). | Selected via **true round-robin interleaving** across all 11 slices so every category achieves `75%–92%` representation (`140` unique wallets). Explicitly labeled `cohort = LEADERBOARD` and never treated as an unbiased market baseline. |
| **Data API v2** | `https://data-api.polymarket.com/v2/trades` | (a) Outcome-agnostic **organic flow baseline** (`cohort = ORGANIC_FLOW`): samples global `BUY` tape (`0.005 <= p <= 0.25`, notional $\ge \$15$) + recently closed markets blind to buyer PnL; (b) **Direct Maker/Taker attribution** via `taker_only=true` vs `taker_only=false` matched on `(transaction_hash, token_id, size)`. | Assembles **`87` non-leaderboard organic long-shot wallets** (completely excluded from all 179 discovered leaderboard wallets) and replaces raw fill-count heuristics with exact on-chain maker/taker role attribution. |
| **Data API v2** | `https://data-api.polymarket.com/v2/activity` | Wallet-level activity ledger (`TRADE`, `SPLIT`, `MERGE`, `REDEEM`, `CONVERSION`, `REWARD`) up to `5` pages (`2,500` records/wallet). | Captures CTF splits/merges and NegRisk conversions for exclusion filtering. Explicit truncation audit recorded in `wallet_ingest_meta.json` (`is_truncated` from API `pagination.has_more`). |
| **Gamma API** | `https://gamma-api.polymarket.com/markets?condition_ids=...` | Batch lookup (both default open and `closed=true`, 20 `condition_id`s/batch) for authoritative **ex-ante scheduled `endDate`**, `volume`, `liquidity`, `negRisk`, `category`, `outcomePrices`, and parent `eventSlug`. | Resolved **`7,087 / 8,391` (`84.5%`)** active non-dust long-shot markets directly by `condition_id` (`8,144` total cached entries), providing exact ex-ante `endDate` timestamps instead of realized `closedTime`. |
| **CLOB API** | `https://clob.polymarket.com/markets/{condition_id}` & `/prices-history` | (a) **Authoritative resolution ground truth** (`closed`, `neg_risk`, `tokens[].winner`, official Polymarket `tags`); (b) Historical price trajectories (`interval=max`, `fidelity=360`) for CLV/MFE coverage diagnostics. | Resolved **`7,076 / 8,380` (`84.4%`)** active markets (`1,304` `404`s, primarily custom multi-leg sports parlays). `prices-history` coverage on settled tokens is empirically sparse (`4%–12%`), reported transparently in all dossiers. |

---

## 2. Dataset Summary & Cohort Coverage Audit

- **Active Wallet Cohort (`wallet_seeds.json`, `wallet_ingest_meta.json`):** **`227` unique wallets** (`140` round-robin `LEADERBOARD` + **`87` outcome-agnostic `ORGANIC_FLOW`**).
- **Leaderboard Category Interleaving Coverage (Zero Dropped Categories):**
  - `OVERALL`: `45/49` (`91.8%`) · `POLITICS`: `16/20` (`80.0%`) · `SPORTS`: `16/20` (`80.0%`) · `CRYPTO`: `16/20` (`80.0%`) · `ECONOMICS`: `16/20` (`80.0%`) · `TECH`: `16/20` (`80.0%`) · `WEATHER`: `15/20` (`75.0%`) · `CULTURE`: `15/20` (`75.0%`) · `FINANCE`: `15/20` (`75.0%`).
- **Activity Ledger Volume & Truncation Audit:** **`492,305` total activity records** (`max 2,500` records/wallet). Because high-frequency accounts exceed 2,500 lifetime events, **`119/140` (`85.0%`)** of `LEADERBOARD` wallets and **`62/87` (`71.3%`)** of `ORGANIC_FLOW` wallets hit the pagination cap (`is_truncated = True`). All tables and dossiers flag `is_truncated` explicitly so truncated windows are never represented as complete lifetime histories.
- **Clean Realized Directional Long-Shot Positions (post Tier 1 filters, resolved markets only, non-MM/arb wallets):**
  - **`ORGANIC_FLOW` (Outcome-Agnostic Baseline):** **`1,120` positions** across **`875` canonical events** and `63` clean wallets (**`$303,030`** staked; `927` positions / `743` events / `$289,241` staked among `ev >= 6` multi-event wallets).
  - **`LEADERBOARD` (PNL-Seeded Cohort):** **`882` positions** across **`589` canonical events** and `86` clean wallets (**`$2,734,962`** staked; `712` positions / `486` events / `$1,909,998` staked among `ev >= 6` multi-event wallets).
  - **Combined Pool (Reported for Completeness Only, Never as Baseline):** **`2,002` positions** across **`1,413` canonical events** and `149` clean wallets (**`$3,037,991`** staked).

---

## 3. Critical Methodological Safeguards Implemented

1. **Elimination of Redemption-Selection Bias:** `stage2_classify.py` prohibits inferring `settled_price = 1.0` from `REDEEM` events when authoritative CLOB/Gamma resolution is missing, preventing un-redeemed losing holds from being silently dropped.
2. **Symmetric Unresolved-Market Rule:** Unresolved markets (`settled_price is None`) are excluded **symmetrically across all exit modes** — open swings and open partial exits are NOT admitted into realized statistics while open holds are excluded. All **`1,704` non-MM open/unresolved positions** (`$324,363` staked: `1,416` open holds, `218` open swings, `30` open partials, `40` open cash-outs) are tracked separately in `cross_cuts.json`.
3. **Ex-Ante Horizon Clock & Symmetric Late-Entry Cutoff:** Entry horizon uses **ex-ante scheduled Gamma `endDate`** (never realized `closedTime`, eliminating outcome leakage). Date-only midnight-UTC fallbacks (`DATE_ONLY_MIDNIGHT_UTC`) are separated into their own diagnostic bucket so intraday entries on date `D` are never misread as negative post-close hours. The `< 1.0h` pre-end / post-end cutoff is applied **100% symmetrically to winners, losers, and unresolved trades** (`2,893` excluded: `317` winners, `2,387` losers, `189` unresolved).
4. **Separation of `SETTLEMENT_CASHOUT` from `CONVEXITY_SWING`:** Exits selling `>= 80%` of shares at `exit_vwap >= 0.85` are classified as `SETTLEMENT_CASHOUT` (economically equivalent to winning holds) rather than `CONVEXITY_SWING` (`exit_vwap < 0.85`), eliminating ex-post exit-mode endogeneity.
5. **Canonical Underlying Event Clustering & Tightened Hedge Exclusion:** Nested deadline rungs (e.g., `...-by-november-30-2026` and `...-by-december-31-2026`) are collapsed into a single `canonical_event_key` for event counts, `n_boot = 2,000` event-clustered bootstrap 90% CIs, leave-top-1/2-out sensitivity, and conservative worst-case-correlated hold Z-scores. Partial hedges are excluded whenever `other_usdc >= 0.15 * buy_usdc` OR `other_usdc >= $5,000` (`1,968` positions excluded).
6. **Authoritative Tag Taxonomy:** Market categories use exact Polymarket CLOB `tags` and Gamma `category` precedence before word-boundary text fallback, eliminating substring collisions (e.g., `Awards` matching `war` or `Fed` matching sports tokens).

---

## 4. Reproducibility & Execution Sequence

```bash
# Run from the root of this isolated research folder (Python 3.9+ stdlib only):
python3 scripts/stage2_ingest.py            # 1. Round-robin LB + organic seeds, v2/activity, batch Gamma meta
python3 scripts/stage2_resolve_markets.py   # 2. Authoritative CLOB resolution enrichment
python3 scripts/stage2_classify.py          # 3. Tier 1 & Tier 2 classification, CIs, leave-k-out sensitivity
python3 scripts/stage2_reverse_engineer.py  # 4. Population sizing/span audits, maker/taker feeds, CLV/MFE, dossiers
```
