# Stage 2: data pipeline and methodology

Stage 2 deliverable 1. Everything here is reproducible from `scripts/` (see the run `README.md`
for commands). All data are public and unauthenticated. Pull date: 2026-12-03 (UTC).

## 1. Sources actually used

| Layer | Endpoint | Used for |
|---|---|---|
| Market metadata | Gamma `GET /markets/keyset` (cursor pagination, `include_tag=true`) | Universe of resolved markets: condition id, token ids, outcomes, final prices, volume (shares/pairs), NegRisk flag, tags, fee schedule, scheduled end, realised close, event id |
| Trades | Data API v2 `GET /v2/trades?condition=` with `taker_only=true` and `false` | Every fill of a sampled market from each wallet's perspective; maker/taker tag |
| Wallet positions | Data API v2 `GET /v2/positions?user=` (`status=CLOSED`, and `OPEN` with `include_archived=true`) | Full position history per wallet: entry price, size, cost, realised and total PnL, first/last event time |
| Wallet activity | Data API v2 `GET /v2/activity?user=` | Trades plus on-chain position operations: `SPLIT`, `MERGE`, `CONVERSION` (NegRisk), `REDEEM`, rewards, rebates |
| Wallet profile | Data API v2 `GET /v2/user-stats` | PnL composition, maker rebates, liquidity-reward income, fill counts |
| Price paths | Data API v2 `GET /v2/prices-history` (3-hour buckets, permanent tier) | Market-snapshot calibration, entry context, mark-to-market after entry |
| Discovery seeds | Data API v2 `GET /v2/biggest-winners`, `GET /v2/leaderboard` | Supplementary candidate seeds only |

**On-chain ground truth.** The Data API v2 activity feed is an index of the on-chain CTF Exchange,
NegRisk adapter and Conditional Tokens events (fills, splits, merges, conversions, redemptions) keyed
by proxy wallet and transaction hash. It was used in place of a direct Polygon log scan. No RPC or
subgraph queries were made, so this run does not independently verify the indexer against chain logs.

**API notes that affect reproduction.** Data API v1 is retired. v2 paginates by signed cursor only.
Gamma rejects deep offsets, so the universe pull partitions by month of end date and walks each
partition with the keyset route. No authentication is needed. Observed throughput was about
5–6 thousand rows per second with 8 workers; no `429` responses were returned.

## 2. Pipeline

```
01_markets.py        Gamma closed markets, end date >= 2025-06-01, volume >= 10,000 -> 497,023 markets, $87.3B volume
04_sample.py         category mapping; stratified sample for trade pulls             -> 2,808 markets
02_pull_market_data  all fills of sampled markets (taker feed + all-rows feed)       -> 17.3M feed rows
06_build_trades.py   maker/taker tag, market join, share-based cumvol_before         -> 12.46M wallet-side fills, 643k wallets, $1.08B gross
07_calibration.py    event-clustered unweighted & stratum-weighted ROI; drift; MFE
08_price_history.py  3-hour paths for 7,200 markets (600 per category, life >= 2 days)
11_path_calibration  market-snapshot calibration; hold vs take-profit rules
03_seeds.py          winner boards -> 1,109 wallets with a >= 4x winning position
10_sample_wallets.py outcome-agnostic wallet discovery from sampled trades           -> 1,240 wallets
05_pull_wallets.py   position history + profile card for 2,251 wallets (15-page base + 400-page uncensoring pass for 71 non-MM truncated wallets)
09_wallet_registry   cross-status dedup, Tier-1 filters, grace-window split, Tier-2 metrics, registry
13_verify_priority   paginated conversion/split counts (all 173 priority wallets); post-structural base rates; dossier trade verification
12_dossiers.py       activity + taker feeds (up to 120 pages), fee-tolerant maker join, exit-adjusted concurrent capital, 37 dossiers
14_summary_tables, 15_registry_tables   tables used in the write-ups
```

### 2.1 Universe and categories
Closed markets with scheduled end on or after 2025-06-01 and lifetime Gamma volume of at least
10,000 (Gamma reports cumulative share/pair volume rather than USDC notional: median ratio of
taker share sum to Gamma `volume` is 1.000 across the 2,808 sampled markets, whereas taker USDC
sum to Gamma `volume` has median 0.507). Category is the first matching rule over Gamma tags, in
this order: `crypto_updown` (recurring up/down), `esports`, `sports`, `weather`, `geopolitics`,
`elections`, `politics`, `crypto_other`, `finance_econ`, `tech`, `culture`, `other`. The universe
is dominated by count by recurring crypto up/down (188k markets) and sports (173k); by volume by
sports ($41B).

### 2.2 Trade sample
2,808 markets: 12 categories × 6 volume tiers (10k to 10M), fixed quota per cell (one-third quota
for `crypto_updown`), drawn with a fixed seed and stratum sampling weights (`weight = N_stratum / n_stratum`).
Markets above 10M are excluded from the trade sample because of row counts; they remain covered
through wallet histories. Both trade feeds were pulled in full for every sampled market (no market
was truncated). A fill appears once per participating wallet; a row is tagged **taker** if it also
appears in the taker-only feed, otherwise **maker**. Because cells have equal quotas, `07_calibration.py`
reports **both** unweighted (equal-quota stratified) and stratum-weighted (`weight`-scaled) pooled
metrics on every table so equal-quota distortions are transparent.

### 2.3 Wallet cohorts and uncensoring pass
Two cohorts, kept distinguishable throughout:
- **Sample cohort (outcome-agnostic).** From the sampled trades, wallets were selected on long-shot
  *activity* only: clean long-shot positions in ≥ 4 events or ≥ $5k long-shot stake, long-shot focus
  ≥ 15%, low inventory-selling and two-sided shares. Outcomes were not used. This cohort gives
  unbiased base rates.
- **Seed cohort (winner boards).** Wallets holding at least one position on the biggest-winners
  boards with payout multiple ≥ 4, across 12 categories and two windows. This cohort is selected on
  a win, so it is only a discovery aid; its base rates are reported separately and its statistics
  always include "best event removed" versions.

An initial 15-page cap (15,000 rows per status) truncated 102 high-activity accounts, of which 71
were not flagged as market makers after deduplication and `profile_pnl` NaN handling (including
large sports and crypto profiles with lifetime PnL > $100k–$18M). A targeted uncensoring pass
(`05_pull_wallets.py --list data/processed/truncated_non_mm.txt --max-pages 400 --refetch-truncated`)
pulled 6.30M position rows and completely uncensored **69 of the 71** accounts (only two accounts,
`0x821dab` and `0xe9076a`, genuinely exceeded 400,000 rows per status). Across all 2,251 wallets,
33 remain truncated (31 MM-flagged + 2 non-MM above 400k rows) and cannot qualify.

## 3. Measurement choices and the traps they address

| Trap | What was done |
|---|---|
| **Outcome leakage through realised close time** | "By date X" markets close early when the event happens, so measuring a horizon back from the realised close puts YES-resolving markets at "1 day before close" while their price is still low. All horizon work uses **ex-ante** clocks only: time to the *scheduled* end date, or market age. |
| **Volume-threshold selection & unit matching** | Markets were admitted on lifetime Gamma share volume ≥ 10,000. `06_build_trades.py` computes share-based `cumvol_before` (taker `size`, matching Gamma's unit) and keeps only BUY fills after `cumvol_before >= 10,000` (91.0% of BUY fills across 2,804/2,808 markets; USD-based `cumvol_usd_before` had silently dropped 445 low-price markets). |
| **Within-event dependence (NegRisk siblings)** | Sibling contracts inside one NegRisk event share correlated outcomes. `07_calibration.py` clusters bootstraps by **`event_id`** (2,292 events across 2,804 markets), not `condition_id`, matching the event-clustered bootstraps in `11_path_calibration.py` and `09_wallet_registry.py`. |
| **Cross-status `(CLOSED, OPEN/REDEEMABLE)` double-counting** | Querying both `status=CLOSED` and `status=OPEN&include_archived=true` returns overlapping token rows while positions transition through redemption. `09_wallet_registry.py` deduplicates deterministically on `(queried_wallet, proxy_wallet, token_id)` prioritizing `CLOSED` *before* computing condition-level costs, `f_two_sided`, PnL, and ROI (removing 31,412 duplicate rows out of 10.18M). |
| **MFE dust & post-decision leakage** | `ls_mfe_band_role.csv` restricts future prints strictly to **pre-decision (`ttd_h > 0`) AND non-dust (`usd >= 10`)**, and reports both all-side and **SELL-side** 2×/3×/5× touch rates so post-resolution jumps and sub-$10 dust prints cannot inflate excursion probabilities. |
| **Dossier maker/taker fee-size mismatch & truncation** | `/trades?taker_only=true` reports net-of-fee share sizes on fee-bearing markets, so exact matching on `size` misclassifies genuine taker fills as maker. `12_dossiers.py` matches on `(transaction_hash, token_id, side, round(price, 6))` with nearest-size pairing, pulls up to 120 pages for both `/activity` and `/trades?taker_only=true`, preserves truncation flags on both feeds, and restricts maker-share computation to the overlapping window if truncated. |
| **Exit-adjusted concurrent capital** | `12_dossiers.py` releases capital at the actual exit timestamp (`s_last`) for exited positions (proportionally for partial exits) and at `closed_time_ts` only for held shares, reporting both exit-adjusted `peak_concurrent_ls_cost` and the hold-only benchmark. |
| **Post-`end_date` grace-window transparency** | Registry exclusion `f_post_end` drops entries > 24h after `end_date`. To test sensitivity to the `0–24h` grace window, `09_wallet_registry.py` explicitly splits clean long-shot positions, cost, PnL, and ROI into strictly pre-`end_date` (`first_entry_at <= end_ts`) vs `0–24h` grace window (`registry_grace_window_sensitivity.csv`). |
| **Survivorship / lucky winners & structural accounts** | Outcome-agnostic cohort for base rates; ROI ex-top-1 and ex-top-3 events; event-cluster bootstrap `P(ROI > 0)`; hits-vs-price Z; quarterly consistency; paginated conversion/split screening (`max_pages=50`, `capped=0`) across all 173 priority wallets; post-structural robust-directional base rates in `registry_base_rates.csv`. |

Fees: the taker fee is estimated per fill as `shares × rate × p × (1 − p)` with the market's own
`feeSchedule.rate`, and `roi_net_fee` columns include it. Maker rebates and liquidity rewards are not
added to maker returns, so maker returns are slightly understated.

## 4. Known limitations

### 4.1 Position-level entry price
The positions endpoint reports `avg_price` for the current lot together with cumulative `total_size`.
Cost imputed as `avg_price × total_size` is therefore wrong when tokens were obtained by NegRisk
conversion or split rather than bought, or when a position was closed and re-opened at a different
price. Checked against actual fills for all 37 deep-dive wallets (`tables/dossier_verification.csv`):
for 31 of 33 robust directional wallets, 95–100% of classified long-shot positions are confirmed by
BUY fills (VWAP ≤ 0.27 covering ≥ 50% of imputed cost; the remaining two are at 89% and 95%); for
the 4 structural wallets with hundreds of conversions and splits, only 32–75% are confirmed and
trade-verified ROI drops to 6–25%. Priority wallets with ≥ 20 conversions + splits and ≥ 5 per 100
long-shot positions are flagged **structural** (20 of 173; 10 of 81 robust) and separated from
directional base rates and rankings.

### 4.2 Other limits
- The market-anchored positions route does not return every historical holder, so it was not used
  for discovery; the trade feed was.
- 3-hour path prices are bucket observations without spread, and in thin pre-event books they can sit
  far from any executable price. Path tables overstate what a trader could have captured, most of all
  in sports and weather before the book fills in.
- Maker/taker is inferred from feed membership, not from on-chain order roles.
- Nine high-frequency dossier wallets still hit the 120,000-row activity cap (zero hit the 120,000-row
  taker cap); their activity-feed fingerprints cover the most recent 120k events and are flagged
  `activity_truncated = True`. Registry metrics for those wallets come from the complete uncensored
  positions dataset.
- Multi-wallet operators are not clustered automatically. Five deadline-harvester wallets share
  exact start/stop/rotation timestamps (`2024-12-29/31` to `2025-12-10` -> `2025-12-11` to `2026-04-07`)
  and are explicitly treated as one operator cluster in the fragility audit.
- Cross-venue hedges are invisible.
- Category for markets outside the pulled universe (older or below 10k volume) comes from a keyword
  match on slugs and is approximate.
- The trade window is November 2024 to December 2026, dominated by 2025-10 onward; long-shot
  economics may differ in other regimes.
