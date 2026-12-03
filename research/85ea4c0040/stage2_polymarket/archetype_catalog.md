# Reverse-engineering dossiers and archetype catalog

Stage 2 deliverable 4. Built from **37** deep-dive wallets (`dossiers/<wallet>.md`,
`tables/dossier_metrics.csv`, `tables/dossier_verification.csv`: 33 robust directional + 4
structural) and checked against all **71** robust directional wallets of the registry and the
population tables. Wallets are referred to by the first eight characters of their address; full
addresses are in `candidate_registry.md`.

Fingerprint fields used below:
- **Maker share**: share of long-shot buy dollars absent from `/trades?taker_only=true`, matched
  robustly on `(transaction_hash, token_id, side, round(price, 6))` with nearest-size pairing (fixing
  fee-deducted size mismatches in the taker feed).
- **Peak concurrent**: exit-adjusted peak simultaneous long-shot cost, releasing sold capital at
  `s_last` (proportionally for partial exits) and held shares at market close.
- **Laddered**: share of positions built with ≥ 3 transactions at ≥ 2 prices.
- **Hours to end**: from first entry to the scheduled end date (median).
- **Entry context**: token price 24 hours before entry relative to entry VWAP, on a random 40 entries
  per wallet; *after drop* = it was > 25% higher, *after rise* = > 20% lower.
- **24h mark**: token price 24 hours after first entry relative to entry VWAP (median; share positive).
- **Stake slope**: slope of log stake on log entry price. 0 = constant dollars per position,
  1 = constant number of shares (constant payout target).

Sizing in one line, across all archetypes: slopes sit between −0.1 and 0.9 with a median near 0.35.
Stakes rise with price, less than proportionally. Nobody sizes to a constant payout, and nobody
bets more on cheaper tokens. Median stakes are $10–$950; the largest single stake is 2.6% of
cumulative long-shot cost for the median robust directional wallet.

---

## A1. Domain-specialist holder
**Example:** `0x94c4fe` (M tier). 49 events, $136k cost, +$371k, ROI 273% (129% without the best
three events), hits-vs-price Z 4.8, 99% of positions confirmed by fills. (Secondary small example:
`0xffe792`, S tier, elections 67%, 67 events, $15k cost, +$13k, ROI 89%, 4% ex top 3.)

| | |
|---|---|
| Markets | Elections 67% of stake: US Senate and House races, German state elections; binary and NegRisk mixed; YES 79% / NO 18% |
| Price | Mean 10c; 17% ultra, rest core and near |
| Timing | Median 60 hours before scheduled end; 32% inside 24 hours; 20% more than 30 days out; market age 60 days at entry (mature markets, not new listings) |
| Entry | 67% passive; 70% laddered, accumulation completes in ~3 hours; 53% of entries in quiet tape |
| Exit | Holds 65% to resolution. Hold ROI +390%, active-exit ROI +51% |
| Sizing | Median stake $624, 90th percentile $3.9k, largest $13.9k; slope 0.49; exit-adjusted peak concurrent $43.8k |
| Mark-to-market | 24h median +4%, 61% positive |

**Lifecycle.** "Republicans win the Mississippi Senate race 2026": one buy of 114,486 NO at 11c
($12,593) on 2026-11-01, two days before the vote; redeemed for $114,486 on 2026-11-12.

**Apparent edge.** Better probability estimates in a narrow domain, expressed late (days before a
scheduled vote), at 5–15c rather than at lottery prices, in size.
**Who is on the other side.** Favourite holders at 85–95c who treat a safe seat as certain.
**Capacity.** Tens of thousands per position in liquid election markets.
**Replicability.** Low without a domain model. 49 events is a small sample; the population result
for election long-shots is strongly negative (−37% maker, −73% taker unweighted; −34% / −72%
weighted), so this account is an exception to its category, not an expression of it.

## A2. Crypto barrier-tail buyer
**Examples:** `0xab51c5` (L; 459 events, $201k, +$351k, ROI 175%, 84% ex top 3 events, Z 7.7),
`0x530e6c` (M; 102 events, $134k, +$84k, ROI 63%, 18% ex top 3, Z 4.1), `0xe700c3` (M; 46 events,
$103k, +$55k, ROI 53%, 3% ex top 3, Z 4.9). 14 of the 71 robust directional wallets have
non-recurring crypto as dominant category ($2.47M cost, $0.80M PnL—note $1.35M of that cost is the
newly uncensored generalist flipper `0x4ffe49`, see A4).

| | `0xab51c5` | `0x530e6c` | `0xe700c3` |
|---|---|---|---|
| Markets | "Will X reach / dip to $P this week / month", "above $P on date", token-sale thresholds | "Will ETH / SOL / BTC dip to $P" | same family plus launches |
| Price | mean 3c, 65% ultra | mean 5c | mean 13c |
| Hours to end (median) | 21 | 85 | 214 |
| Maker share (fixed join) | **52%** | **0% (100% taker)** | **92%** |
| Hold share | 83% | 28% | 65% |
| Median stake / largest | $90 / $7.8k | $268 / $7.5k | $950 / $9.7k |
| Exit-adjusted peak concurrent | **$26.2k** | **$19.9k** | **$25.4k** |
| 24h mark, share positive | 33% | 20% | 47% |

**Lifecycle (`0xab51c5`).** "Will Hyperliquid reach $76 in August?": 80 buy fills between 08-11 and
08-19 at 2.3–5c, 70.7k shares for about $1.94k, mostly resting orders refreshed daily. On 08-20 the
price target came into range: sold 41.4k shares at 0.79–0.95 for $38.1k over 08-20 and 08-21,
redeemed the remaining 29.3k at $1.

**Fragility audit on `0xab51c5` (essential caveat for Thesis 1):**
1. **Single-quarter concentration:** **`2026Q3` accounts for 93.0% of lifetime long-shot PnL**
   (+$326,097 out of +$350,512 on $63.1k cost). Across the other seven quarters combined, PnL is
   +$24,415 on $137,452 (+17.8% ROI), including a **−71.4% (−$21,459)** drawdown in `2026Q1`.
2. **Cross-event correlation across same-week crypto strikes:** Although `0xab51c5` traded 459
   distinct `event_id`s, **98.6% of its lifetime PnL came from just three consecutive settlement
   weeks (`2026-08-17` to `2026-09-06`)** spanning 48 correlated crypto target events moving on the
   same late-August volatility shock (`35.7% + 34.7% + 28.2%`). Removing the top 3 *weeks* drops
   `0xab51c5`'s ROI from +174.8% (and +83.7% ex-top-3 *events*) to **+3.0%**. Clustering the
   bootstrap by settlement week (47 weeks) widens the 90% CI from `[+79%, +285%]` to `[+21%, +356%]`.
3. **Price-band mismatch against the population table:** `0xab51c5` earned **105.0%** of its PnL
   (+$367.9k, +381.8% ROI) at **`≤ 5c`** (48% of cost) while *losing* −28.1% at 5–10c (−$19.3k)
   and −2.5% at 10–15c. By contrast, in the sampled trade table (`ls_category_band.csv`),
   stratum-weighted `crypto_other` returns are negative at `<0.5c` (−75.4%) and `2–5c` (−7.7%),
   and positive primarily in **`10–25c`** (+27.9% to +37.7% weighted; +74.7% to +103.6% unweighted).

**Apparent edge.** Long volatility / barrier-touch convexity against carry-seeking NO buyers. Entry
style spans 0% (`0x530e6c`, 100% taker after fixing the fee-size join bug) to 92% (`0xe700c3`)
passive, confirming selection rather than execution drives the sign—but the realized record is far
more regime-concentrated and cross-event correlated than raw event counts imply.
**Population check.** `crypto_other` long-shots returned +67.2% maker / +77.9% taker unweighted
and **+29.4% / +28.8% stratum-weighted** (all CIs spanning zero); the wallet cohort lost 15.3%.
**Capacity.** $20k–27k exit-adjusted concurrent seen; individual tickets up to $8–10k.

## A3. Deadline resting-bid harvester (single-operator 5-wallet cluster)
**Examples:** **Five** wallets in the robust directional set share near-identical fingerprints AND
synchronized start/stop/rotation timestamps, revealing a single operator cluster:

| Wallet | Active span (clean LS) | Events | Total Cost | Total PnL | Total ROI | Pre-`end_date` Cost (share) | Pre-`end_date` PnL (share) | Pre-`end_date` ROI (Z) | `0–24h` Grace ROI |
|---|---|---|---|---|---|---|---|---|---|
| `0xf1f06f` | `2024-12-29` -> `2025-12-10` | 357 | $57.9k | +$57.9k | **+99.9%** | $35.4k (61.1%) | +$37.1k (**64.0%**) | **+104.7%** (12.4) | +92.5% |
| `0xfb81f2` | `2024-12-30` -> `2025-12-10` | 730 | $90.5k | +$57.8k | **+63.9%** | $55.0k (60.8%) | +$42.0k (**72.7%**) | **+76.4%** (10.0) | +44.4% |
| `0x2cde80` | `2024-12-30` -> `2025-12-10` | 686 | $73.1k | +$36.7k | **+50.2%** | $42.7k (58.4%) | +$35.9k (**97.8%**) | **+84.1%** (—) | +2.6% |
| `0x51727c` | `2024-12-31` -> `2025-12-10` | 261 | $41.8k | +$35.3k | **+84.4%** | $20.4k (48.8%) | +$25.0k (**70.9%**) | **+122.6%** (—) | +48.0% |
| `0xfd4263` | `2025-12-11` -> `2026-04-07` | 339 | $73.1k | +$25.1k | **+34.3%** | $42.3k (57.9%) | +$20.3k (**81.0%**) | **+48.0%** (6.6) | +15.5% |

**Fragility & grace-window audit:**
1. **Sequential rotation & cessation:** Four parallel wallets launched Dec 29–31, 2024 (`0xf1f06f`
   and `0xfb81f2` within 4 minutes of each other) and **all four stopped on the exact same evening,
   `2025-12-10`**. The fifth wallet (`0xfd4263`) started **8 hours later (`2025-12-11 14:04`)** and
   **ceased trading completely on `2026-04-07`** (last position `2026-04-14`), 8 months prior to the
   data pull. These represent **one operator**, not five independent confirmations.
2. **Sharp ROI decay:** Realised ROI decayed from **+50%–100%** in the 2025 batch down to **+34.3%**
   in the 2026 successor wallet (`0xfd4263`) before stopping altogether.
3. **Pre-`end_date` vs `0–24h` grace-window split:** Although 43–60% of positions (39–51% of cost)
   were entered inside the `0–24h` post-`end_date` grace window, **strictly pre-`end_date` entries
   (`first_entry_at <= end_ts`) generated 64%–98% of total PnL and outperformed grace-window entries
   on every single wallet** (+48% to +123% ROI pre-end; ex-top-3 pre-end ROI +81% / +59% / +30% on
   `0xf1f06f` / `0xfb81f2` / `0xfd4263`, with pre-end win Z of 6.6–12.4). Grace-window ROI collapsed
   from +92.5% (`0xf1f06f`) to +15.5% (`0xfd4263`) and +2.6% (`0x2cde80`). Thus, the deadline
   capitulation edge was genuinely pre-`end_date`—but clearly decayed and lacks post-April-2026
   evidence.

| Fingerprint (4 deep-dive A3 wallets) | |
|---|---|
| Markets | Generalist: no category above 27% of stake. Daily/weekly deadline markets, ~30% NegRisk |
| Side | NO 51–58%, YES 32–34%: buys whichever side has been abandoned |
| Price | Mean 5–11c |
| Entry | 95–99% passive; single fill per position; 79–80% after a price drop |
| Exit | Holds 82–89% to resolution; rare sales at 3–4.6× entry |
| Sizing & capacity | Flat median $78–120; exit-adjusted peak concurrent **$5.1k–$8.3k** per wallet |

**Lifecycle (`0xf1f06f`).** "Israel strike on Yemen by September 5?": NO bought 2025-08-30 in two
passive fills, 1,393 shares at 1c and 1,598 at 15c ($254 total); redeemed $2,991 on 09-06.

## A4. Passive tail flipper (penny-tick liquidity provider)
**Examples:** `0xee6712` (2,162 events, $196k, ROI 11%, Z 2.1, peak $11.5k), `0x99a18b` (1,030
events, $189k, ROI 17%, Z −2.0, peak $30.1k), `0x7ab6ac` (L; 1,107 events, $356k, ROI 5%, Z −4.3,
peak $64.8k), `0x4ffe49` (**newly uncensored L tier**; 19,860 events, **$1.35M cost**, +$9.0k, ROI
**0.7%**, Z **−9.0**, 98% passive, peak $20.9k), `0xf8ccc5` (665 events, $80k, ROI 48%, 100%
passive, peak $6.7k), `0x626801` (177 events, $38k, ROI 24%, peak $16.8k), `0xb41ead` (**newly
uncensored**; 1,238 events, $28k, ROI 12%, Z −2.2, 91% passive, peak $5.0k), `0x0f5801` (316 events,
ROI 127% but 4% ex top 3, peak $20.3k). This is the modal robust account: **42 of 71** robust
directional wallets hold ≤ 25% of positions to resolution, with median entry 2.0c, median stake
$20, median ROI 10.3%, and Z near zero (0.42).

| | |
|---|---|
| Markets | Generalist across all categories (dominant category share 19–34%). Long-dated allowed |
| Price | 0.4c–6c mean (mostly 0.4–2c); 63–97% ultra |
| Entry | 89–100% passive; laddered resting bids |
| Exit | Sells 74–99% of positions; median sale at **1.1–1.5×** entry (one or two ticks above bid) |
| Hold-to-resolution result | Hold ROI −95% to −100% on what is left; Z strongly negative (down to −9.0) |
| Sizing & capacity | Median $20–210; exit-adjusted peak concurrent **$5.0k–$64.8k** (substantially lower than hold-only estimates because inventory turns over quickly) |

**Apparent edge.** Not prediction and *not* beating a 50% 2× martingale barrier. Once post-decision
and sub-$10 dust prints are excluded from `ls_mfe_band_role.csv`, even passive buys below 10c
touch 2× on SELL-side prints only **38.0%–45.4%** of the time (all strictly below 50%). Instead,
A4 accounts earn **1.1–1.3×** (one or two ticks of bid-ask spread at the bottom of the book, where
passive makers beat takers by 3–9 percentage points on bounce rates). Scaling to $1.35M (`0x4ffe49`)
compresses ROI to 0.7%.

*(Note on generalist passive holders: `0x7a6192` [L tier, 560 events, $230k, +$31k, ROI 14%, 4% ex
top 3, Z 7.4, 94% hold, 100% passive, peak $35.1k] is a rare large passive generalist that holds
long-dated bids rather than flipping; `0x250c20` [$47k, ROI 18%, 52% hold, 99% passive] sits
between A2 and A4.)*

## A5. Catalyst swing trader (geopolitics)
**Examples:** `0x9524e6` (156 events, $117k, ROI 143%, 22% ex top 3, Z 0.7, maker 38%, peak $12.7k),
`0x4d1de1` (112 events, $55k, ROI 136%, 8% ex top 3, Z 0.9, maker 41%, peak $11.6k), and `0x1b7401`
(S; 52 events, $8k, ROI 136%, 0.3% ex top 3, 1% maker, peak $1.6k). 14 robust directional wallets
have geopolitics as dominant category, with median hold share 4%.

| | |
|---|---|
| Markets | "Will X happen by date" on wars, strikes, leadership changes, referendums; YES 82–90% |
| Price | Mean 6–12c |
| Timing | Median 197–424 hours to scheduled end; 29–34% more than 30 days out |
| Entry | 59–62% **taker** (`0x9524e6`, `0x4d1de1`); 2–3 transactions per position |
| Exit | Sells 69–88% of positions, 53–82% fully; median sale near entry (1.03–1.05×), first sale ~20h after entry |
| Result by mode | Hold ROI −80% and +5%; active-exit ROI +159% and +137% |
| Sizing & capacity | Median $40–181; exit-adjusted peak concurrent **$11.6k–$12.7k** |

**Apparent edge.** Headline-driven timing on dramatic YES contracts: cannot pick resolutions (Z < 1),
losses on held positions, and profit concentrated in one or two events. Geopolitics long-shots lose
at resolution (−18% maker, −46% taker unweighted; −13% / −44% weighted). Low replicability.

## A6. News / momentum taker
**Examples:** `0x81ca49` (S; tech 99%; 24 events, $9k, ROI 345%, 57% ex top 3, Z 4.8, 1% maker,
peak $2.4k), `0x40601b` (S; finance 65%; 88 events, $18k, ROI 79%, 14% ex top 3, Z 2.2, 30% maker,
peak $2.6k).

| | `0x81ca49` | `0x40601b` |
|---|---|---|
| Maker share | 1% | 30% |
| Entry context | 65% after a rise, 6% after a drop | 45% after a rise |
| Hours to end (median) | 318 | 131 |
| 24h mark | median **+137%**, 81% positive | median +13%, 62% positive |
| Hold share | 58% | 47% |
| Exit-adjusted peak concurrent | **$2.4k** | **$2.6k** |

**Apparent edge.** Buying *into strength* with market orders on discrete announcements (model
releases, product launches, earnings, data prints) where prices under-react initially. Smallest
capacity ($2–3k concurrent) and small samples; opposite of the population taker average (−7.5%
unweighted / −23.6% weighted 24h drift).

## A7. Weather bucket buyer
**Examples:** `0x2b2866` (S; weather 100%; 149 events, $11k, ROI 115%, 38% ex top 3, Z 3.0, 81%
maker, peak $0.9k), `0x6f4682` (S; weather 60%; 104 events, $13k, ROI 124%, 17% ex top 3, Z 1.7,
49% maker, peak $2.1k), and **`0x6a8d17` (newly uncensored M tier; weather 100%; 4,016 events,
$188k cost, +$10.3k PnL, ROI 5.5%, ex top 3 0.5%, Z 0.06, 74% maker, 83% hold, peak $3.5k)**.
7 robust directional wallets total, median hold share 72%.

| | Small specialists (`0x2b2866`, `0x6f4682`) | Scaled high-frequency (`0x6a8d17`) |
|---|---|---|
| Markets | Daily highest-temperature NegRisk ladders | Same, 4,016 events across many cities |
| Price | Mean 4–8c | Mean 10c |
| Timing | 72–97% inside final 24h | Median 29h before scheduled end |
| ROI / ex-top-3 / Z | 115–124% / 17–38% / 1.7–3.0 | **5.5% / 0.5% / 0.06** |
| Exit-adjusted peak concurrent | **$0.9k–$2.1k** | **$3.5k** |

**Scale & weighting reality check.** Uncensoring `0x6a8d17` directly demonstrates the capacity cliff
in weather: deploying 15× more capital ($188k vs $11–13k) across 4,016 events collapses ROI from
>100% down to **5.5%** (with Z = 0.06 and trade-verified ROI over the most recent 3,035 positions
at just 1.0%). Consistent with this, stratum-weighting `ls_category_role.csv` collapses population
weather ROI from +96.6%/+87.1% unweighted to **+6.9%/−6.4% weighted**, and the wallet cohort as a
whole lost 7.3%. High replicability from public station/forecast data, but severe capacity ceiling.

## A8. Short-dated crypto tail
**Examples:** `0x8ff043` (607 events, $41k, ROI 171%, 22% ex top 3, 97% maker, exit-adjusted peak
**$1.2k**), `0xa4f844` (1,703 events, $22k, ROI 117%, 76% ex top 3, Z 3.8, 6% maker, peak **$0.6k**),
`0x068d05` (S; 810 events, $19k, ROI 17%, 98% maker, peak **$0.7k**).
`0xa4f844` takes trailing 5-minute sides ~36 seconds before expiry (latency play against live spot);
`0x8ff043` and `0x068d05` passively flip daily/short-dated tails. Stratum-weighted `crypto_updown`
is **−31%** across both roles and the wallet cohort lost **40.4%**, the worst category in the data.
Tiny capacity (<$1.5k concurrent) and latency-bound.

## A9. In-play collapse bidder (esports)
**Example:** `0x1b9a92` (682 events, $81k, ROI 22%, 20% ex top 3, Z 2.7, 98% maker, exit-adjusted
peak **$2.3k**). Passive bids at 1–9c on collapsing sides in live Dota 2 maps, flipped within
minutes at ~1.3× (91% sold, hold ROI −100%). Esports long-shots lose 35–36% unweighted (22–25%
weighted) held to resolution. Automation-bound in-play liquidity provision.

## A10. NegRisk ladder builder (structural; not a directional long-shot account)
**Examples:** `0x063aee` (L; 239 conversions, 210 splits, peak $51.4k), `0x5e222c` (L; 143, 117,
peak $37.1k), `0xd8c4d4` (L; 160, 284, peak $11.6k), `0xc4d679` (M; 119, 225, peak $21.1k).
**20 of 173** priority wallets (**10 of 81** robust) carry this flag under full paginated screening
(`max_pages=50`, `capped=0`). Only **32–75%** of apparent long-shot positions are confirmed by BUY
fills (`dossier_verification.csv`), and trade-verified ROI drops to **6–25%** (vs 17–43% in the
registry). Outright NegRisk long-shots lose −32% to −77% unweighted (−20% to −90% weighted).

## Note on Sports Moneylines (post-uncensoring assessment)
Before uncensoring, 22 of the 66–71 truncated non-MM accounts had sports as their dominant category,
including multi-million-dollar lifetime winners. Uncensoring 69 of 71 up to 400 pages resolved this
completely: **zero high-scale directional sports long-shot holders exist in the pool.** Large sports
winners were either two-sided market makers (`0x204f72`: 84% two-sided, −51% on one-sided long-shots;
`0x5a218c`: 53% two-sided) or favourite/mid-price bettors with < 1% long-shot focus (`0xfc25f1`:
0.3% focus, −11% on long-shots). The 6 robust directional accounts whose top category happens to be
sports (`$0.18M` cost, `$24k` PnL, median ROI 11.6%, median hold share 14%) are all diversified
passive flippers (`0x626801`, `0x705d31`, `0xb41ead`; sports is only 19–33% of their stake).

---

## Cross-archetype summary

| Archetype | Edge source | Selection skill (Z) | Entry | Exit | Tier | Peak concurrent (exit-adj.) | Fragility / replicability note |
|---|---|---|---|---|---|---|---|
| A1 Domain specialist holder | Better probabilities, late, at 5–15c | High | Mostly passive | Hold | M | $44k | Needs domain model; small N (49); category −37%/−73% |
| A2 Crypto barrier-tail buyer | Under-priced touch probability / vol | High | Any (0–92% maker) | Mostly hold | M–L | $20–27k | **Fragile concentration:** `0xab51c5` 93% in `2026Q3`, 98.6% in 3 weeks, ≤5c vs trade-sample 10–25c mismatch |
| A3 Deadline resting-bid harvester | Capitulation selling near deadlines | Very high | Passive, single fill | Hold | M | $5–9k | **Single 5-wallet cluster:** pre-end edge real (64–98% of PnL), but decayed (100%->34%) and stopped Apr 2026 |
| A4 Passive tail flipper | Tick-level spread (1.1–1.3×) | None or negative | Passive ladders | Sell at 1.1–1.5× | M–L | $5–65k | High mechanical replicability; low ROI (0.7–17% at scale); <50% 2× SELL touch |
| A5 Catalyst swing trader | Timing of headline repricing | None | Taker | Sell within a day | M | $12k | Weakly replicable; top-heavy |
| A6 News / momentum taker | Information or reaction speed | High | Taker into strength | Mixed | S | $2–2.4k | Needs private/fast information; tiny capacity |
| A7 Weather bucket buyer | Intraday observations vs ladder | Moderate (small) / ~0 (scale) | Mixed–passive | Mostly hold | S–M | $1–3.5k | Public data, daily repetition; ROI compresses to 5.5% at $188k (`0x6a8d17`); weighted pop +7%/−6% |
| A8 Short-dated crypto tail | Latency vs reference price | Moderate | Taker at bell / passive | Hold / flip | S–M | < $1.5k | Automation & latency-bound; cohort −40% |
| A9 In-play collapse bidder | Live-game overreaction | Low | Passive | Flip in minutes | M | $2k | Automation-bound live liquidity |
| A10 NegRisk ladder builder | Conversion mechanics + ladders | None | Passive ladders | Sell at ~5× | L | $12–51k | Structural, not directional; verified ROI 6–25% |

## What the hypotheses said

| ID | Hypothesis | Result |
|---|---|---|
| W1 | Most apparent winners are one or two events | **Supported.** Seed cohort median ROI drops from +11.6% to −20.1% without its best event; even `0xab51c5` drops from +175% to +3% without its top 3 correlated settlement weeks |
| W2 | A minority has skill beyond price | **Supported.** 9.0% of qualifying sample wallets have Z > 2 against 2.3% expected; 32 of 71 robust directional wallets have Z > 2 |
| W3 | Robust accounts are category specialists | **Rejected for the majority.** Median dominant-category share is 36.1% vs 62.6–63.1% for the rest; only 27 of 71 exceed 60% |
| W4 | Robust accounts enter passively | **Supported.** 89.2% maker share vs 42.7% in sampled trades; exceptions include `0x530e6c` (0% maker, fixed join), A5, A6, and 5-min A8 |
| W5 | Active exits do not beat the wallet's own hold counterfactual | **Rejected for flippers, supported for selectors.** Flippers earn everything from 1.1–1.5× exits (hold ROI −95% to −100%); selectors (`0xab51c5`, `0x94c4fe`) lose money selling winners early |
| W6 | Robust accounts size small and flat | **Supported.** Median stake $27 vs $68–72; largest stake 2.6% of cumulative cost vs 7.5–8.0%; stake-price slopes 0–0.9 |
| W7 | A material share of raw low-price fills is not directional | **Supported.** A third of long-shot dollars removed by filters; 528 of 2,251 wallets MM-flagged (including 51 of 71 uncensored high-activity accounts); 20 of 173 priority wallets structural |
