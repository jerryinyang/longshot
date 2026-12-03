# Prioritised candidate registry

Stage 2 deliverable 3. Full data: `tables/registry_all.csv` (2,251 wallets, every metric after
cross-status deduplication and uncensoring), `tables/registry_priority_verified.csv` (173 wallets
that pass the expectancy screen, with fully paginated conversion/split counts),
`tables/registry_base_rates.csv` (post-structural base rates), and `tables/registry_priority.md`
(the same 173 rendered by size tier). Definitions: `classification_rubric.md`. Wallet addresses are
public proxy-wallet addresses; no profile names are recorded.

## 1. Funnel (post-deduplication and uncensoring)

| Step | Wallets |
|---|---|
| Candidate pool with position history pulled | 2,251 (1,240 outcome-agnostic sample cohort, 1,011 winner-board seeds only; 96 of the sample cohort were also seeds) |
| Flagged market maker (after cross-status dedup, `profile_pnl` NaN fix, and 400-page uncensoring pass) | 528 |
| Still truncated by pull cap (31 MM-flagged + 2 non-MM exceeding 400k rows/status) | 33 |
| **Qualify** (≥ 20 events, ≥ $2k, focus ≥ 10%, not MM, not truncated) | **855** |
| Expectancy-ok (best event removed still > 0, bootstrap P(ROI > 0) ≥ 0.8) | 173 |
| Robust pre-structural (best three removed still > 0, ≥ half of ≥ 3 quarters profitable) | 81 |
| Structural (NegRisk conversion / split heavy, paginated `max_pages=50`, `capped=0`) among the 173 | 20 (10 of them robust) |
| **Robust directional** | **71** |

### 1.1 Uncensoring audit of the 71 previously truncated non-MM wallets
Under the initial 15-page cap, 102 wallets were truncated, of which 71 were not flagged as market
makers after cross-status deduplication and NaN handling (including 18 with lifetime PnL > $100k
and 3 > $1M, heavily sports accounts). Re-pulling all 71 up to 400 pages (6.30M position rows)
completely uncensored **69 of 71** (`0x821dab` and `0xe9076a` genuinely exceeded 400k positions)
and resolved the censorship question definitively:

- **51 of 71 (72%) turned out to be two-sided market makers** once their full histories were
  restored (`two_sided_share_all > 30%`, e.g., `0x204f72` [$18.5M lifetime PnL] is 84% two-sided
  and lost −$2.38M [−51%] on its one-sided long-shot legs; `0x5a218c` [$1.11M PnL] is 53%
  two-sided with 2% long-shot focus). The 15-page slice had artificially separated paired sides.
- **13 of the remaining 18 non-MM uncensored wallets failed `ls_focus < 10%`** (e.g., `0xfc25f1`
  [$640k sports PnL] has 0.3% long-shot focus and lost −11% on long-shots; `0xe8dd77` [$208k
  elections PnL] has 1% focus and lost −72%).
- **Only 7 qualified**, of which 3 lost money (−1%, −2%, −56%), 1 (`0x143732`, `crypto_updown`,
  +$195k) failed `expectancy_ok` (`roi_ex_top3 = −14%`), and **only 3 reached `robust directional`**:
  - `0x6a8d17` (weather 100%, 4,016 events, $188k cost, +$10.3k PnL, **+5.5% ROI**, ex-top-3 +0.5%, Z = +0.06, hold 83%)
  - `0x4ffe49` (crypto_other 29% / generalist, 19,860 events, $1.35M cost, +$9.0k PnL, **+0.7% ROI**, ex-top-3 +0.2%, Z = −8.96, 98% passive)
  - `0xb41ead` (sports 19% / generalist, 1,238 events, $28k cost, +$3.4k PnL, **+12.1% ROI**, ex-top-3 +10.5%, Z = −2.21, 91% passive)
- **Zero high-scale directional sports long-shot holders** survived uncensoring, and no newly
  uncensored directional wallet earned more than $10.3k long-shot PnL or > 12% ROI.

## 2. Post-structural base rates: how rare is a real long-shot account?

`tables/registry_base_rates.csv`. The sample cohort was selected without looking at outcomes, so
its rates are the honest ones. Structural accounts are explicitly removed from the directional rates.

| | Sample cohort (outcome-agnostic) | Seed-only cohort (winner boards) |
|---|---|---|
| Qualifying wallets | 715 | 140 |
| Aggregate long-shot ROI | −10.4% on $76.0M | +1.8% on $20.9M |
| Median wallet ROI | −13.1% | +11.6% |
| Share with positive ROI | 34.3% | 60.0% |
| Median ROI with best event removed | −24.0% | −20.1% |
| Share positive with best event removed | 21.8% | 28.6% |
| Share expectancy-ok (all / directional) | 18.9% / 17.1% | 27.1% / 22.1% |
| Share robust pre-structural | 9.9% (71 / 715) | 7.1% (10 / 140) |
| **Share robust directional (post-structural)** | **8.7% (62 / 715)** | **6.4% (9 / 140)** |
| Share with hits-vs-price Z > 2 | 9.0% | 11.4% |

Three things follow:
1. **Serious long-shot buyers lose as a group.** 715 qualifying sample wallets lost 10.4% of $76.0M.
   Larger accounts do worse: across all 855 qualifying wallets, the 108 above $200k lost $6.40M on
   $60.21M (−10.6%; 27.8% profitable, 3.7% robust directional); the 245 below $20k made +$0.05M on
   $2.76M (+1.7%; 44.5% profitable, 9.8% robust directional).
2. **Leaderboard seeds are mostly one-event stories.** 60.0% show positive ROI, and the median flips
   to −20.1% once the single best event is removed. Being on a winner board adds nothing to the
   chance of being robust directional (6.4% against 8.7%).
3. **Fewer than one in eleven qualifying accounts is robust directional (8.7%).** Hits-versus-price
   Z above 2 occurs in 9.0% of the sample cohort against the 2.3% a fair-price null would give, so
   there is a skilled minority, but it is smaller than pre-structural counts suggested.

Of the 71 robust directional wallets, 55 come from the sample cohort only, 9 from seeds only and 7
from both.

## 3. Priority matrix: size × expectancy

Robust directional wallets (`registry_priority_verified.csv`, `robust_directional == True`):

| Size tier | Wallets | Long-shot cost | Long-shot PnL | Median ROI | Median ROI, best 3 events removed | Median events |
|---|---|---|---|---|---|---|
| L (> $200k) | 4 | $2.14M | $0.41M | 9.5% | 3.8% | 834 |
| M ($20k–200k) | 43 | $3.01M | $1.55M | 18.0% | 9.5% | 357 |
| S (< $20k) | 24 | $0.31M | $0.14M | 19.9% | 6.3% | 123 |

**Large long-shot capital and high expectancy almost never coincide.** Of the four robust
directional accounts above $200k cumulative cost, three earn razor-thin margins (`0x4ffe49`: 0.7% on
$1.35M; `0x7ab6ac`: 5.3% on $356k; `0x7a6192`: 13.7% on $230k) and only one (`0xab51c5`, $201k,
175%—93% of which came in a single quarter, `2026Q3`) earns high ROI. Exit-adjusted peak concurrent
long-shot exposure across the 33 robust directional deep-dive wallets is **$0.6k–$64.8k**, median
**$8.1k** (`tables/dossier_metrics.csv`). Observed working-capital capacity is tens of thousands of
dollars, not hundreds of thousands.

By dominant category (`tables/registry_robust_by_category.csv`):

| Dominant category | Wallets | Cost | PnL | Median ROI | Median hold share |
|---|---|---|---|---|---|
| Politics (incl. recurring post-count and mention markets) | 17 | $0.91M | $0.31M | 21.8% | 40% |
| Crypto, non-recurring | 14 | $2.47M | $0.80M | 16.4% | 7% |
| Geopolitics | 14 | $0.62M | $0.31M | 9.2% | 4% |
| Weather | 7 | $0.29M | $0.05M | 37.1% | 72% |
| Sports | 6 | $0.18M | $0.02M | 11.6% | 14% |
| Elections | 5 | $0.78M | $0.44M | 17.4% | 19% |
| Crypto up/down | 3 | $0.08M | $0.10M | 117.4% | 13% |
| Finance / economics | 3 | $0.04M | $0.02M | 24.2% | 19% |
| Esports, Tech | 1 each | $0.08M / $0.01M | $0.02M / $0.03M | 21.6% / 345.3% | 9% / 58% |

## 4. Two families inside the robust set

Splitting the 71 robust directional wallets by hold-to-resolution share:

| Family | Wallets | Cost | PnL | Median ROI | Median entry price | Median stake | Median hits-vs-price Z |
|---|---|---|---|---|---|---|---|
| **Flippers** (hold ≤ 25% of positions) | 42 | $2.28M | $0.63M | 10.3% | 2.0c | $20 | 0.42 |
| Mixed (25–50%) | 8 | $1.72M | $0.32M | 52.0% | 3.5c | $36 | 1.90 |
| **Holders** (hold > 50%) | 21 | $1.46M | $1.15M | 63.9% | 5.7c | $79 | 4.76 |

Flippers are the majority by count. They buy at 1–3c with small clips, sell most positions before
resolution, and show no ability to pick winners (Z near zero; 18 of the 71 have Z below zero).
Holders are fewer, earn most of the dollars ($1.15M of $2.10M), and pick winners well above price.

## 5. How robust accounts differ from the rest

Medians over qualifying wallets (`tables/registry_robust_vs_rest.csv`, 20 structural wallets kept
separate):

| Metric | Robust directional (71) | Other profitable (238) | Unprofitable (526) |
|---|---|---|---|
| Independent events | 333 | 97 | 122 |
| Long-shot cost | $28.1k | $34.3k | $42.4k |
| Mean entry price | 3.6c | 6.0c | 6.3c |
| Median stake | $27 | $72 | $68 |
| Largest stake / total cost | 2.6% | 8.0% | 7.5% |
| Best event's share of winnings | 8.4% | 33.1% | 28.0% |
| Hold-to-resolution share | 14.3% | 50.3% | 56.5% |
| Profit-exit-on-loser share | 40.7% | 11.7% | 8.3% |
| Dominant-category share | 36.1% | 63.1% | 62.6% |
| Hits-vs-price Z | 1.44 | 0.41 | −0.89 |

In the sampled trades, robust directional wallets bought **89.2%** of their long-shot dollars
passively against **42.7%** for everyone else, fully exited 59.2% of positions against 49.8%, and
earned +25.6% against −28.7% (`tables/sample_maker_share_robust_vs_rest.csv`; 67 wallets, 2,747
positions).

## 6. Shortlist for reverse-engineering (37 deep dives)

37 wallets were taken to deep dives: the top 10 robust directional accounts by long-shot PnL, all 4
L-tier robust directional accounts, the top 2 robust directional accounts per dominant category, all
3 newly uncensored robust directional accounts, plus the top 4 structural robust accounts (A10).
Per-wallet files are in `dossiers/`; cross-wallet metrics are in `tables/dossier_metrics.csv` and
trade-level verification in `tables/dossier_verification.csv`. Maker share uses the fixed fee-tolerant
join; concurrent exposure is exit-adjusted.

| Wallet | Tier | Dominant category | Events | Cost | PnL | ROI | Ex top 3 | Z | Entry | Hold | Maker | Peak conc. | Archetype |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `0x94c4fe3b18435aa92024c7c1589537fcda3f43ca` | M | Elections 67% | 49 | $136k | $371k | 273% | 129% | 4.8 | 10c | 65% | 67% | $43.7k | A1 Domain specialist holder |
| `0xab51c55eb5cefec49c52a174acc10b3cd69e2473` | L | Crypto 93% | 459 | $201k | $351k | 175% | 84% | 7.7 | 3c | 83% | 52% | $26.2k | A2 Crypto barrier-tail buyer |
| `0x530e6c4f8250a4247173efb981d46d3081d1cc11` | M | Crypto 99% | 102 | $134k | $84k | 63% | 18% | 4.1 | 5c | 28% | **0%** | $19.9k | A2 (100% taker) |
| `0xe700c328241308094cb87f4734b917e1b1547005` | M | Crypto 68% | 46 | $103k | $55k | 53% | 3% | 4.9 | 13c | 65% | 92% | $25.4k | A2 |
| `0x0f5801f1fe7dbadb5c1e92a310c9871447d90ff0` | M | Mixed (Crypto 33%) | 316 | $197k | $250k | 127% | 4% | 3.1 | 2c | 18% | 96% | $20.3k | A4 Passive tail flipper (top-heavy) |
| `0xf1f06f49be8ce5681752ae80e660aeaace6858df` | M | Mixed | 357 | $58k | $58k | 100% | 79% | 14.7 | 7c | 89% | 99% | $5.1k | A3 Deadline harvester (cluster) |
| `0xfb81f27f1c8758d477332f8e751322c424da1cf3` | M | Mixed | 730 | $90k | $58k | 64% | 41% | 9.5 | 6c | 83% | 99% | $6.3k | A3 (cluster) |
| `0x2cde80346eed526242e266476cfcc65073635b98` | M | Mixed | 686 | $73k | $37k | 50% | 42% | 7.9 | 5c | 82% | 99% | $5.6k | A3 (cluster) |
| `0xfd4263b3ad08226034fe1b1ea678a46d80b58895` | M | Mixed | 339 | $73k | $25k | 34% | 24% | 8.6 | 11c | 86% | 95% | $8.3k | A3 (rotated successor) |
| `0x9524e6caca4da8aa811b57564a0a5a6d9fc286cf` | M | Geopolitics 56% | 156 | $117k | $167k | 143% | 22% | 0.7 | 6c | 35% | 38% | $12.1k | A5 Catalyst swing trader |
| `0x4d1de18e209968c2732cd39fcad91548eee75aa0` | M | Geopolitics 99% | 112 | $55k | $75k | 136% | 8% | 0.9 | 12c | 14% | 41% | $11.6k | A5 |
| `0x1b740123415b0dccff0ee15e199b3508dcb2778c` | S | Geopolitics 75% | 52 | $8k | $11k | 136% | 0.3% | 1.8 | 4c | 73% | 1% | $1.6k | A5/A6 Geopolitics taker |
| `0x81ca49ad9806de2d92782b873bfa7fe051943b87` | S | Tech 99% | 24 | $9k | $33k | 345% | 57% | 4.8 | 8c | 58% | 1% | $2.4k | A6 News / momentum taker |
| `0x40601b813190cee07d18c1a3c67ee3399bdfc1c4` | S | Finance 65% | 88 | $18k | $14k | 79% | 14% | 2.2 | 9c | 47% | 30% | $2.0k | A6 |
| `0x6f46821c6f3f395725e59009c19f1183d6181bba` | S | Weather 60% | 104 | $13k | $17k | 124% | 17% | 1.7 | 8c | 72% | 49% | $2.1k | A7 Weather bucket buyer |
| `0x2b2866a724e73bf45af306036f12f20170b4d021` | S | Weather 100% | 149 | $11k | $12k | 115% | 38% | 3.0 | 4c | 73% | 81% | $0.9k | A7 |
| `0x6a8d1709bfb718d8555d315a983c4816278350f9` | M | Weather 100% | 4,016 | $188k | $10k | 5% | 0.5% | 0.1 | 10c | 83% | 74% | $3.5k | A7 (uncensored high-volume) |
| `0x8ff04326388b1c024c45d7a7ffdd12cdedd0a0ed` | M | Crypto up/down 92% | 607 | $41k | $71k | 171% | 22% | 5.0 | 1c | 13% | 97% | $1.1k | A8 Short-dated crypto tail |
| `0xa4f844fc93bb479ea3f356b43839b0be4055e6a0` | M | Crypto up/down 100% | 1,703 | $22k | $25k | 117% | 76% | 3.8 | 3c | 27% | 6% | $0.6k | A8 (5-min taker) |
| `0x068d05d6dbae73c1115f297384b3e8c9cf5f70d3` | S | Crypto up/down 79% | 810 | $19k | $3k | 17% | 12% | 9.3 | 2c | 4% | 98% | $0.7k | A8/A4 Passive short-dated |
| `0x1b9a92bcab51652475067a8198593c890645a06b` | M | Esports 99% | 682 | $81k | $18k | 22% | 20% | 2.7 | 5c | 9% | 98% | $2.3k | A9 In-play collapse bidder |
| `0x7a6192ea6815d3177e978dd3f8c38be5f575af24` | L | Mixed | 560 | $230k | $31k | 14% | 4% | 7.4 | 8c | 94% | 100% | $35.6k | Passive generalist holder |
| `0x7ab6ac0f0d6ca5a15ec57abeaf413d31c8cdfa77` | L | Mixed | 1,107 | $356k | $19k | 5% | 3% | −4.3 | 2c | 8% | 90% | $64.8k | A4 Passive tail flipper |
| `0x4ffe49ba2a4cae123536a8af4fda48faeb609f71` | L | Mixed (Crypto 29%) | 19,860 | $1.35M | $9k | 0.7% | 0.2% | −9.0 | 1c | 26% | 98% | $20.9k | A4 (uncensored high-volume) |
| `0xf8ccc51356ad11e3d884f4beeaca81bb08fe028a` | M | Mixed (Politics 34%) | 665 | $80k | $39k | 48% | 45% | 5.6 | 1c | 2% | 100% | $6.7k | A4 |
| `0x99a18b3de03fc7bf03bfbfb13f827ef6d018b0c3` | M | Mixed | 1,030 | $189k | $33k | 17% | 12% | −2.0 | 0.4c | 19% | 97% | $30.1k | A4 |
| `0xee6712ea09d6a9c86793bb6dde10ea59040e67a6` | M | Mixed | 2,162 | $196k | $22k | 11% | 10% | 2.1 | 1c | 10% | 97% | $11.5k | A4 |
| `0xffe792b970917313a9f0ab46612812fdfd9189bf` | S | Elections 67% | 67 | $15k | $13k | 89% | 4% | 3.0 | 2c | 53% | 52% | $4.1k | A1/Mixed |
| `0x6268011cdc123d7ab44cabdef70b7a571f286031` | M | Mixed (Sports 30%) | 177 | $38k | $9k | 24% | 29% | 2.0 | 2c | 1% | 89% | $16.8k | A4 |
| `0x250c209da4b8cd7543a12eed529efc68b6982774` | M | Crypto 68% | 1,219 | $47k | $8k | 18% | 12% | 5.9 | 1c | 52% | 99% | $8.1k | A4/A2 Passive penny bidder |
| `0x705d3110b0b4d33fba025f6b36adb2d35c2bf3a9` | M | Mixed (Sports 33%) | 231 | $42k | $5k | 11% | 2% | 1.7 | 4c | 32% | 80% | $9.1k | A4 |
| `0xb41ead279375742d6c2a1a2239bdce56376411fd` | M | Mixed (Sports 19%) | 1,238 | $28k | $3k | 12% | 10% | −2.2 | 6c | 21% | 91% | $5.0k | A4 (uncensored) |
| `0x625ffdb19aacc9ba91ba257022b05b23cfc2e2c0` | S | Finance 43% | 27 | $16k | $3k | 17% | 2% | −0.1 | 4c | 19% | 62% | $8.6k | A4 |
| `0x063aeee10fbfd55b6def10da28e87a601e7deb4b` | L | Post-count ladders | 125 | $871k | $373k | 43% | 11% | −0.9 | 4c | 37% | 89% | $51.4k | A10 **Structural** NegRisk |
| `0x5e222c5667c429e79d0e36d580ed1110cc923993` | L | Post-count ladders | 114 | $620k | $196k | 32% | 8% | 0.1 | 4c | 61% | 82% | $37.1k | A10 **Structural** |
| `0xd8c4d45000b7976d897ab79c21780e46faaa848d` | L | Politics 84% | 177 | $331k | $56k | 17% | 11% | 0.9 | 1c | 57% | 62% | $11.6k | A10 **Structural** |
| `0xc4d679e669c2bb5870781235ae8a409837fe966b` | M | Sports futures 62% | 91 | $52k | $20k | 39% | 2% | 0.2 | 2c | 19% | 96% | $21.1k | A10 **Structural** |

Cost, PnL and ROI are registry values from deduplicated position data. For the four structural
wallets only 32–75% of positions are confirmed by actual BUY fills and trade-verified ROI drops to
6–25%; see `tables/dossier_verification.csv`.

## 7. Caveats specific to the registry

- Selection: the robust label was applied across 855 qualifying wallets. Weak entries with ex-top-3
  ROI of 0.2–5% sit close to noise; only accounts with substantial ex-top-3 ROI, multi-quarter
  breadth, and non-overlapping risk clusters are hard to explain by luck.
- Operator clustering: five deadline-harvester wallets (`0xf1f06f`, `0xfb81f2`, `0x2cde80`,
  `0x51727c`, `0xfd4263`) exhibit synchronized start/stop/rotation timestamps and represent a single
  operator cluster rather than five independent confirmations.
- Cross-event correlation: crypto barrier accounts hold many distinct `event_id`s that resolve on
  the same underlying move in the same week (`0xab51c5`: 98.6% of lifetime PnL in three consecutive
  weeks of Aug–Sep 2026).
- ROI is on cumulative stake, not on bankroll; with fast turnover a 10% ROI on stake can be a high
  return on working capital, and with slow turnover a 100% ROI can be modest.
- Fees are inside realised PnL as reported by the positions endpoint; maker rebates and liquidity
  rewards are outside it.
