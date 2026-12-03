# Long-shots and almost-surebets on Polymarket: is there a harvestable edge at either tail?

*An empirical study of both ends of the favorite–longshot bias on a decentralised prediction market, written up
as a self-contained research report. Read-only research: no orders were placed, no keys or capital were used, and
nothing here is investment advice.*

---

## Abstract

Prediction-market prices are widely reported to be miscalibrated at the tails: cheap outcomes ("long-shots") win less
often than their price implies and expensive outcomes ("favorites") win more often. We ask whether either side of
that bias can be harvested by a new, small participant on Polymarket after fees, spread, capital lock-up, adverse
selection and resolution risk. The study has two cycles. **Cycle 1** tests buying long-shots (≤ 25¢) guided by
external fair-value models. **Cycle 2 ("Track A")** tests the opposite trade — buying heavy favorites (80¢–99.5¢,
"almost-surebets") for yield — and chaining them into synthetic parlays.

On a stratified sample of 2,808 resolved markets and 12.46 million wallet-side fills, plus full position histories of
roughly 2,700 wallets, we find:

1. **Buying long-shots loses money as a population strategy** (−28% to −97% for sub-10¢ taker buys). Public
   fair-value models (weather forecast blends, flat-volatility crypto barrier models) do not beat the market price in
   causal replay, and passive bids in the tail are adversely selected.
2. **A favorite premium exists at 90¢ and above, but it is small**:
   +1.13% net per trade unweighted
   (95% CI -0.69% to
   +2.41%) and
   +1.81% stratum-weighted
   (CI +0.14% to
   +3.11%). It is confined to
   discrete-event and multi-outcome markets; weather and crypto-price favorites are negative.
3. **Most of the favorite left tail is avoidable with ex-ante rules**
   (86.2% of the dollars lost on 90¢+ favorites), and a quarter of
   it is oracle / post-deadline resolution risk.
4. **The premium is not harvestable in practice.** In a strictly causal replay, passive entry is adversely selected
   (-0.74% per dollar); selective taker entry earns
   +2.04% per dollar with a confidence interval that includes losses
   (-3.09% to +4.17%),
   fills about 1.3% of desired size, and returns
   +1.6% a year on a $100k bankroll — below the risk-free rate.
5. **Parlays add nothing.** A ladder's expectancy is exactly its legs' compounded expectancy, and native packaged
   combo long-shots returned -81.2% on stake below 5¢.

**Conclusion:** neither tail offers a demonstrated, scalable edge to a new participant. The project was closed with
the favorite strategy on hold (unproven) and every other candidate rejected.

---

## 1. Background and research questions

The **favorite–longshot bias (FLB)** is one of the oldest regularities in betting markets: bettors overpay for
low-probability outcomes and underpay for high-probability ones. Recent work reports the same pattern on Polymarket
and Kalshi, with makers earning more than takers. Two opposite trading ideas follow, and this project tests both.

**Cycle 1 — long-shots.** Can cheap outcomes be bought profitably if selection is guided by an external fair-value
model and execution is passive?

**Cycle 2 (Track A) — almost-surebets.** Can expensive outcomes be bought for an annualized net yield of at least
10% on locked collateral, after resolution delay and the rare total loss? And can a sequence or combination of such
favorites be turned into a positive-expectancy synthetic long-shot?

### Hypotheses

| ID | Hypothesis | Outcome |
|---|---|---|
| L1 | Unselected long-shot buying has negative expectancy on Polymarket | **Supported** |
| L2 | A minority of accounts earn robust positive returns on long-shots through selection or execution skill | **Supported, but small-capacity** (fewer than 1 in 11 qualifying accounts) |
| L3 | External fair-value models (weather ensembles, option-implied volatility) identify mispriced long-shots | **Not supported** in replay |
| L4 | Passive bidding captures the maker premium in the long-shot tail | **Not supported** (adverse selection) |
| F1 | Favorites priced ≥ 90¢ are underpriced after fees | **Supported, small** |
| F2 | The sign of the favorite edge depends on market domain and horizon | **Supported** |
| F3 | Raw returns on long-dated favorites are compensation for time, not mispricing | **Supported** |
| F4 | The favorite left tail (total losses) is largely predictable from ex-ante features | **Supported** |
| F5 | A new participant can capture the favorite premium with resting bids | **Refuted** |
| F6 | The filtered favorite strategy clears a 10% annualized net yield with statistical support | **Not supported** |
| P1 | A sequential ladder of favorites has the same expectancy as its legs compounded | **Supported** |
| P2 | Native multi-leg combos carry a large embedded cost for the long-shot side | **Supported** |
| P3 | Correlation between simultaneous favorites creates combo mispricing larger than the vig | **Not supported** |

A literature review (93 verified sources for Track A, plus the Cycle 1 matrices) and the full hypothesis list are in
`research/track_a/stage1_literature/` and `research/85ea4c0040/stage1_literature/`.

---

## 2. Data

All data are public and unauthenticated (Polymarket Gamma metadata, the CLOB book endpoint and the Data API; weather
and crypto reference data from public providers). Raw pulls are not in this repository; every script that produced
them is.

| Dataset | Content |
|---|---|
| Market universe | 497,023 resolved markets with scheduled end ≥ 2025-06-01 and ≥ 10,000 shares traded |
| Trade tape | Stratified sample of 2,808 markets (12 categories × 6 volume tiers, fixed seed); every fill from both the taker and all-rows feeds; 12.46M wallet-side fills, 643k wallets, entries from late 2024 to December 2026 |
| Price paths | 3-hour price history for 7,200 markets (600 per category) |
| Long-shot wallets | Position histories for 2,251 wallets (outcome-agnostic sample cohort + winner-board seed cohort) |
| Favorite wallets | Uncensored position histories for 450 wallets (300 outcome-agnostic, 150 winner-board seeds); 4.3M position rows, none truncated |
| Combo markets | 750 packaged "combo / parlay" markets, all trades |
| Live recorder | Order-book snapshots and resolution-state changes, run for part of one day before closure (not used in any result) |

Sampling weights (`N_stratum / n_stratum`) let every population table be reported both **unweighted** (equal-quota
sample) and **stratum-weighted** (scaled to the universe).

---

## 3. Methods

**Units and returns.** A fill is a BUY at a given price held to resolution. Net ROI = Σ profit / Σ cost after the
market's taker fee (`rate × p × (1 − p)` per share; makers pay none). For favorites we also report the **annualized
yield on locked collateral**, 365 × Σ profit / Σ (cost × days locked), with lock split into time before the scheduled
end and settlement lag after it.

**Clocks.** Every stratification, filter and gate uses only *ex-ante* clocks (the scheduled end date; game start for
sports). The realised resolution time is used solely to measure how long capital was locked.

**Inference.** Confidence intervals come from a two-way cluster bootstrap over event × settlement week (2,000
draws), which respects dependence between markets of the same event and between markets resolving in the same week.

**Left-tail autopsy.** Every sampled market in which the eventual loser was bought at ≥ 90¢ was listed, described
with ex-ante and path features, and classified by failure mode; candidate exclusion rules were then scored on fills,
applied identically to winners and losers, with a train / test split by entry date (2026-03-01).

**Wallet analysis.** Two cohorts are kept separate: an outcome-agnostic cohort selected on activity only (the source
of base rates) and a winner-board cohort (discovery only). Positions are de-duplicated per wallet and token,
outcomes come from the official resolution, market makers and structural converters are screened out, and capital
is released at the actual exit or redemption time.

**Causal replay.** Strategies are replayed on the trade tape with a hard separation: decisions at time t₀ read only
prints strictly before t₀; fills read only prints after t₀. Resting bids are filled only by taker flow that traded
*strictly through* the bid price, at 20% participation. Sizing is quarter-Kelly under per-order (1%), per-event (2%),
per-cluster (10%) and total exposure caps on a fixed $100k bankroll.

**Stress testing.** 10,000 fifty-two-week paths per configuration, block-bootstrapping weekly opportunity sets and
re-drawing outcomes at 1×, 2× and 3× the historical upset rate with correlated upsets inside each week × category
cluster.

**Guardrails.** Ten rules distilled from bugs found in earlier passes were enforced throughout and are unit-tested
where possible: ex-ante clocks only; no outcome-conditioned filters; causal gates; symmetric treatment of resolved
and open positions; position de-duplication without status; paginated structural checks; share-denominated volume
filters; uncensored wallet pulls; clustered inference with strictly-through passive fills; and programmatic binding
of every reported number to a results table. (The measured numbers in this README are filled in from the CSVs by
`scripts/render_track_a.py`; `--check` re-derives them.)

---

## 4. Results

### 4.1 Cycle 1 — long-shots

- **Population.** Sampled taker buys below 10¢ lost 28–96% unweighted (21–97% stratum-weighted) held to resolution.
  715 qualifying outcome-agnostic accounts lost 10.4% of $76.0M staked. Multi-outcome long-shots lose in every band;
  horizons beyond 30 days are worst.
- **Who wins.** 71 of 855 qualifying accounts (8.7% in the outcome-agnostic cohort) were robustly profitable after
  removing structural accounts. They are mostly passive, small-stake, diversified, and exit-driven; peak concurrent
  capital of the robust accounts was $0.6k–$65k (median about $8k). After uncensoring truncated histories, most
  apparent large winners turned out to be two-sided market makers.
- **Model replays.** Three candidate designs were specified and replayed:
  weather temperature ladders priced from forecast blends (did not beat the market price; passive book
  −9.9%, CI −48% to +35%); crypto barrier tails priced from volatility models (+3.4%, CI −17% to +28%:
  indistinguishable from zero); and pre-deadline capitulation bids (no edge after April 2026). Parameter sweeps
  were flat — no setting created an edge the defaults lacked.
- **A methodological finding.** An earlier taker result of about +24% for the weather design was produced by a gate
  that looked at future prints. With the causal gate the same book shows no supported edge. Details:
  `experiments/E1_weather_replay/ERRATUM_taker_gate.md`.

Sources: `research/85ea4c0040/`, `research/80a0013ffc/`, `docs/model/`, `experiments/E1`–`E4`.

### 4.2 Cycle 2 — favorites: calibration

| Price band | Net ROI per trade (unweighted) | 95% CI | Net ROI (stratum-weighted) | 95% CI | Mean days locked |
|---|---|---|---|---|---|
| 80–85¢ | -5.02% | -19.50% … +6.95% | -8.60% | -33.23% … +7.78% | 25.4 |
| 85–90¢ | +2.34% | -6.96% … +8.35% | +3.67% | -3.36% … +8.59% | 25.3 |
| 90–95¢ | +2.12% | -2.31% … +4.96% | +3.51% | -0.93% … +6.12% | 23.6 |
| 95–98¢ | +1.60% | -0.17% … +2.64% | +2.20% | +0.29% … +3.27% | 18.1 |
| 98–99.5¢ | +0.15% | -1.13% … +0.75% | +0.34% | -0.80% … +0.97% | 13.1 |

- The premium appears from about 85–90¢ upward and vanishes at 98¢+, where there is almost no room left to earn.
- **Domain decides the sign.** At 90¢+: weather -4.59%,
  crypto price targets -2.30%,
  against politics +2.40% and
  culture +2.63%. Continuously observed
  quantities (prices, temperatures, counters) can still cross a threshold at 95¢; discrete events mostly cannot.
- **Structure.** Multi-outcome ("NegRisk") favorites are the cleanest stratum:
  +1.95%
  (CI +0.55% to
  +2.87%).
- **Time value.** Favorites more than 30 days from their scheduled end earn
  +2.76% per trade but over
  48.3 days of lock — a yield of
  20.9%, consistent with a discount for
  waiting rather than mispricing.
- **Settlement lag is minor at population level**: 1.4 of
  17.5 days locked.

### 4.3 The left tail of favorites

Of 2,791 sampled markets with a buy at ≥ 90¢, the eventual loser was bought at ≥ 90¢ in
454 ($5.56M of
$220.33M traded at those prices).

| Failure mode | Markets | Share of dollars lost | Removed by the ex-ante filter |
|---|---|---|---|
| Price path crossed a barrier or strike | 62 | 37.0% | 84.1% |
| Counted / measured quantity landed elsewhere | 67 | 14.5% | 73.9% |
| Oracle dispute recorded | 18 | 13.9% | 99.0% |
| Discrete news / event shock | 80 | 13.1% | 69.5% |
| Bought after the scheduled end and still lost | 33 | 12.3% | 99.8% |
| In-play sports comeback | 35 | 9.1% | 100.0% |
| Thin / stale print | 155 | 0.1% | 100.0% |

A four-part ex-ante filter — exclude weather and crypto-price markets; enter only ≥ 24 hours before the scheduled
clock; require that the favorite has not traded below 85¢ in the previous 72 hours; require ≥ 10,000 shares already
traded — removes 86.2% of the dollars lost while discarding
64.0% of winners' profit. On the fills that pass it, historical ROI was
+2.09% before March 2026
(CI -0.40% to +3.45%) and
+3.05% after
(CI +2.38% to +3.99%).
This describes fills that *happened*; §4.5 asks whether a newcomer could have obtained them.

Two practical lessons: the "buy at 97¢ after the event is decided and wait for settlement" trade is where oracle and
wording risk concentrates, and a favorite still trading at 85–90¢ after its deadline is disputed, not cheap.

### 4.4 What real favorite buyers earn

Among 160 outcome-agnostically selected, directional favorite
wallets ($630.19M of resolved favorite positions):

- pooled ROI +0.60%;
  72.5% of accounts profitable;
- the **median account earns 4.5% a year on its
  peak capital** — roughly the risk-free rate; 31.2%
  clear 10%;
- 41 accounts are robust (profitable, ≥ 10% annualized, consistent
  across quarters, shallow drawdown), running a median $134,903
  of peak capital.

| Position type | Cost | Avg entry | Realised ROI | Days locked | of which settlement lag | Yield on locked capital |
|---|---|---|---|---|---|---|
| Bought before the outcome was decided | $943.42M | 0.970 | +0.98% | 33.8 | 3.0 | 10.6% |
| Bought after the outcome was decided | $122.01M | 0.985 | +0.24% | 3.4 | 3.4 | 25.7% |

Post-outcome "settlement-delay" buying is a genuine but thin carry, and it is a side activity of ordinary favorite
buyers rather than a population of specialists. Most capital sits at 98¢+, where the pre-outcome yield is
2.7%.

### 4.5 Can a newcomer harvest it? (causal replay)

| Strategy (filtered favorites, full period) | Fills | Share of desired size filled | Avg entry | Win rate | Return per $1 | 95% CI | Days locked | Yield on locked capital | Return on $100k bankroll / yr |
|---|---|---|---|---|---|---|---|---|---|
| Resting bid (passive) | 2,190 | 7.7% | 0.957 | 95.0% | -0.74% | -5.50% … +2.83% | 28.6 | -9.5% | -2.3% |
| Selective taker | 1,122 | 1.3% | 0.961 | 98.0% | +2.04% | -3.09% … +4.17% | 23.1 | +32.2% | +1.6% |
| Unfiltered resting bid (for comparison) | 4,267 | 4.9% | 0.954 | 92.8% | -2.78% | -6.73% … +0.36% | 40.0 | -25.4% | -13.6% |

- **Resting bids are adversely selected.** A bid just inside the spread on a 95¢ favorite is hit when the price is
  falling through it: the passive book bought at 0.957 and won only
  95.0% of its shares.
- **The taker result is not stable.** Before March 2026 it earned
  +0.29% per dollar
  (9 losing markets); after, +4.26%
  (2 losing markets). The good half reflects a quiet left tail, not a
  demonstrated edge.
- **Capacity is the binding constraint.** Only a few percent of the bankroll is ever deployed
  (5.0% for the taker book).
- **Stress.** With upsets at twice their historical rate, the taker book's median one-year return falls from
  +1.9% to
  +0.2%; at three times,
  -1.5%. Ruin is not a
  risk at this sizing — the exposure caps see to that — but there is no return left to protect.

### 4.6 Parlays and synthetic long-shots

- **Ladders.** Rolling a stake through *k* consecutive favorites has exactly the compounded expectancy of the legs.
  On 95–97¢ legs a 3× payout needs about 27 consecutive wins and 20× about
  74. A 45-leg ladder completes
  43.7% of the time for a
  6.24× payout, and because each leg locks capital for weeks,
  a 25-leg ladder with short legs takes a median 198 days.
- **Native combos.** Buyers of the all-legs-hit side of packaged combo markets earned a net ROI of
  -81.2% below 5¢ and
  -48.8% at 15–30¢. The request-for-quote combo builder has no public
  data and could not be audited.
- **Correlation.** Upsets among simultaneously open favorites cluster weakly (weekly upset-count variance is
  1.63× the independent benchmark), but the joint win probability of two favorites on the same
  day and category exceeds the product of their prices by a factor of only
  1.015 — not enough to pay the combo fee and spread.

---

## 5. Discussion

**The bias is real; the opportunity is not.** Both tails are miscalibrated in the direction the literature predicts,
yet in both cases the gap between "the average historical fill made money" and "a new order would make money" is the
whole story. Three mechanisms recur:

1. **Adverse selection of passive orders.** In both tails, the fills a resting order actually receives are the ones
   it should not want. Maker premia measured on historical fills belong to incumbents with queue position, inventory
   and information, and do not transfer to a new bid.
2. **Small edge against lumpy losses.** A 96¢ favorite earns four cents or loses ninety-six. A two-percent edge is
   undone by doubling a two-percent upset rate, and a sample of a few hundred events cannot distinguish those worlds.
3. **Time and capacity.** Much of the favorite return is compensation for waiting, and the size that can be filled
   at decision-time prices is a small fraction of what a sizing rule asks for.

**What is robust.** The domain split (discrete events versus continuously observed quantities), the avoidability of
most of the favorite left tail by simple ex-ante rules, the concentration of resolution risk in post-deadline
purchases, and the arithmetic futility of parlays.

**What is not.** Any point estimate of the harvestable return. Every full-period strategy-level confidence interval in
this study includes zero.

---

## 6. Limitations

- **Sample.** Strategy replays use 2,808 markets, not the full universe; several strata contain only tens of losing
  markets, so left-tail estimates are wide.
- **Execution model.** There is no historical order book. Bid and ask are proxied by the last taker print on each
  side, and fills by subsequent prints. A planned live-book shadow evaluation ended when the project closed.
- **Selection of rules.** The category exclusion was motivated by the full-sample table, so it is not strictly
  out-of-sample; this is flagged wherever it is used.
- **Fees over time.** Many sampled fills pre-date taker fees. Under the current schedule the fee on a 95¢ purchase is
  roughly a quarter of a percent of stake — a large share of the measured edge.
- **Not modelled.** Holding rewards on eligible long-dated markets; request-for-quote combo pricing; on-chain
  redemption timing beyond the reported resolution time.
- **Literature review.** Sources were verified against bibliographic APIs, but most were read at abstract depth and
  many 2026 items are unrefereed preprints.
- **Tooling.** The analysis, code and write-up were produced with substantial AI assistance and reviewed through
  tests, an independent code review and programmatic checks of reported numbers; errors may remain.

---

## 7. Repository guide

| Path | Content |
|---|---|
| `docs/research/plan.md`, `plan_v2_pivot.md` | Research plans for Cycle 1 and Track A, including the ten guardrail rules |
| `research/85ea4c0040/`, `research/80a0013ffc/` | Cycle 1 literature reviews, population study, wallet registries and dossiers |
| `docs/model/` | Cycle 1 cross-run synthesis, model specification and experiment blueprint |
| `experiments/E1`–`E4` | Cycle 1 replays (weather, crypto barriers, sweeps and Monte Carlo, conditional probes) |
| `research/track_a/` | Track A: literature (`stage1_literature/`), empirical findings and tables (`stage2_polymarket/`), model specification and verdict (`synthesis/`) |
| `experiments/A1_yield_engine_replay/`, `A2_synthetic_ladder_replay/` | Track A replays, stress tests and ladders |
| `experiments/00_live_book_recorder/` | Read-only live recorder (books, external signals, resolution states) |
| `src/longshot/` | All analysis code; `tests/` holds the unit tests |
| `scripts/render_track_a.py` | Fills document numbers from result tables; `--check` verifies them |

**Reproducing.** Python ≥ 3.12 with the packages in `pyproject.toml`. Raw data must be re-pulled from the public
APIs with the scripts in `research/*/scripts/` and `src/longshot/track_a/pull.py`; step-by-step commands are in
`research/track_a/README.md` and each experiment's README. The compact result tables behind every number in this
document are committed.

**Privacy.** Wallet addresses are public on-chain identifiers and are kept so results can be checked. Platform
display names of traders have been replaced with stable pseudonyms (`trader-xxxxxx`).

**Status.** Closed on 2026-12-03. Not investment advice; prediction markets may be restricted in your jurisdiction.
