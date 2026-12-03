# Candidate model theses

Three directions that clear the plan's exploratory bar (localised positive expectancy plus a
repeatable mechanism), recalibrated after all pipeline fixes, uncensoring, and fragility audits,
followed by one combined design and rejected directions. These are thesis statements for Phase 4,
not specifications: every number below is an observed value from this run, not a forecast.

Shared structural rules, taken from the population evidence and applied to all three:

| Rule | Evidence |
|---|---|
| Binary markets, or NegRisk only with a joint model of the whole ladder | NegRisk long-shots bought outright: −32% to −77% unweighted (−20% to −90% weighted) in every band |
| Entry window 6 hours to 30 days before the scheduled end | > 30 days: −31% / −45% unw. (−31% / −51% w); < 6 hours as taker: −30% unw. / −43% w |
| Passive entry by default; cross the spread only against an explicit fair value | Maker–taker gap 5–53 points; taker 24h mark −7.5% unw. / −23.6% w |
| Flat, small stakes; **correlated-cluster caps** (not just per-event caps) | Robust directional: median stake $27, largest stake 2.6% of cumulative cost; same-week crypto strikes move as one factor |
| No fresh buying below 2c except as resting bids intended for 1–2 tick resale | Hold-to-resolution below 2c: 0–1.3% hit rate; pre-decision SELL-side 2× touch is only 31–42% |
| Evaluate on events *and* time clusters, with ex-top-3 ROI and cluster bootstraps | Seed cohort: +11.6% median ROI becomes −20.1% without its best event; `0xab51c5` +175% becomes +3.0% without its top 3 weeks |

---

## Thesis 1: Volatility-anchored barrier tails (crypto price-target markets)

**Edge thesis.** "Will X reach / dip to $P by date" contracts are barrier options. Carry-seeking NO
buyers and makers quoting far strikes can underprice touch probability relative to terminal
probability and clustered crypto volatility.
**Other side.** Carry-seeking NO buyers and makers quoting far strikes.

**Evidence & recalibrated fragility assessment (Confidence: Low–Moderate).**
- *For:* `crypto_other` is the **only** major category staying consistently positive in both
  unweighted (+67.2% maker / +77.9% taker) and stratum-weighted (+29.4% / +28.8%) trade tables
  (event-clustered 90% CIs span zero: −21% to +79% weighted). Fourteen robust directional accounts
  have `crypto_other` as top category ($0.80M profit); three A2 deep dives show Z of 4.1–7.7 across
  0% (`0x530e6c`, 100% taker) to 92% (`0xe700c3`) passive entry.
- *Against (critical fragility findings):*
  1. **Extreme temporal & cross-event concentration in `0xab51c5`:** **93.0%** of its lifetime
     long-shot PnL (+$326k of +$351k) came in a single quarter (`2026Q3`), and **98.6%** came in
     just **three consecutive settlement weeks (`2026-08-17` to `2026-09-06`)** across 48
     correlated crypto strike events. Removing those 3 weeks drops ROI from +174.8% (and +83.7%
     ex-top-3 *events*) to **+3.0%**, and `2026Q1` suffered a −71.4% (−$21.5k) drawdown.
  2. **Price-band mismatch:** `0xab51c5` made **105.0%** of its PnL at `≤ 5c` (+382% ROI) while
     losing −28.1% at 5–10c and −2.5% at 10–15c—whereas the sampled trade table (`ls_category_band.csv`)
     shows `crypto_other` strength primarily in **`10–25c`** (+27.9% to +37.7% stratum-weighted)
     and negative weighted returns at `< 0.5c` (−75.4%) and `2–5c` (−7.7%).
  3. **Cohort reality check:** Heavy long-shot buyers as a group still lost 15.3% in `crypto_other`,
     and recurring `crypto_updown` is −31% stratum-weighted (−40.4% in cohort).

| Component | Recalibrated direction |
|---|---|
| Universe | Binary touch and terminal crypto markets on liquid assets with listed options / deep spot history; 1 day to 4 weeks to end |
| Price-band design | **Primary focus on 5–25c (especially 10–25c)** where population stratum-weighted returns are positive; restrict `< 5c` strictly to extreme implied-vs-market vol divergences rather than blanket lottery buying |
| Fair-value engine | Touch vs terminal probability from options-implied + fat-tailed realised volatility; signal = `p_model / ask` |
| Entry | Resting bids refreshed daily; cross spread only when `p_model / ask` clears spread + adverse-selection buffer |
| Exit | Hold by default; sell when bid exceeds fair value |
| Sizing | Shrunk Kelly (model weight 0.2–0.35) **jointly capped at the weekly underlying-asset factor level** (treating same-week BTC/ETH/alt strikes as correlated draws, not independent bets) |
| Capacity seen | $20–26k exit-adjusted concurrent, tickets to $8–10k |
| First experiments | Out-of-sample replay of *all* resolved barrier markets across quiet (`2026Q1`) and volatile (`2026Q3`) regimes; separate touch vs terminal contracts; test 5–10c vs 10–25c vs ≤5c explicitly with weekly-clustered CIs |

---

## Thesis 2: Observable-state ladders close to settlement (weather first)

**Edge thesis.** In daily temperature ladders, public station observations and short-range ensemble
forecasts narrow the intraday maximum distribution faster than retail-dominated ladder books update.
**Other side.** Favourite-bucket buyers and stale resting asks.

**Evidence & recalibrated capacity assessment (Confidence: Moderate at tiny scale; Low at scale).**
- *For:* Unweighted sampled trades +96.6% maker (+5% to +193%) / +87.1% taker; path snapshots +84%
  one day out; two independent Stage 1 working papers agree; S-tier specialists `0x2b2866` and
  `0x6f4682` earned 115–124% over 104–149 events with 72–97% of entries in the final 24 hours.
- *Against (weighting & uncensoring findings):*
  1. **Stratum-weighting collapses population ROI** from +96.6%/+87.1% to **+6.9% maker / −6.4%
     taker** (CIs spanning −51% to +59%), showing that small high-weight weather markets do not
     carry the same mispricing.
  2. **Direct scale-compression proof:** Uncensoring `0x6a8d17` (M tier, 100% weather, 4,016 events,
     $188k cost, $3.5k concurrent—daily turnover across 4,016 markets) shows ROI collapsing to **5.5%** (0.5% ex top 3, Z = 0.06,
     1.0% verified ROI on its latest 3,035 positions). Cohort-wide weather buyers lost 7.3%.

| Component | Direction |
|---|---|
| Universe | Liquid daily highest-temperature NegRisk ladders in top-volume cities; extendable to other published-measurement ladders |
| Fair-value engine | Joint bucket probabilities from forecast ensembles + live station observations across the full ladder |
| Entry | Final 24 hours; passive preferred; 2–4 adjacent underpriced buckets |
| Exit | Mostly hold (observed 72–83%); sell when bid passes fair value |
| Sizing | Mutually-exclusive shrunk Kelly; hard ceiling in the **low thousands** per account to avoid compressing ROI |
| Capacity seen | $0.9k–$2.1k concurrent at high ROI; $3.5k concurrent ($188k cumulative across 4,016 daily events) compresses to ~5% ROI |
| Why pursue despite size | Hundreds of independent daily events per month: best statistical test bed for Phase 4 fair-value, sizing, and execution pipelines—not a standalone large-capital strategy |

---

## Thesis 3: Passive tail liquidity with a strictly pre-deadline capitulation overlay

**Edge thesis.** At the bottom of the book (0.5–5c), one tick is a large percentage spread; patient
passive quoting captures **1.1–1.5×** bid-ask bounce (spread capture, *not* a >50% 2× martingale
violation). Near scheduled deadlines, impatient holders occasionally dump live positions into thin
resting bids at steep discounts.
**Other side.** Lottery-ticket takers; impatient or capitulating holders.

**Evidence & recalibrated fragility assessment (Confidence: High for low-ROI tick flipping; Low–Moderate for deadline overlay).**
- *For (passive flipping):* 42 of 71 robust directional accounts hold ≤ 25% of positions (median
  entry 2.0c, median stake $20, median ROI 10.3%, Z = 0.42); robust directional accounts are 89.2%
  passive vs 42.7% in sampled trades.
- *Correction on MFE / exits:* Strictly pre-decision (`ttd_h > 0`), non-dust (`usd >= 10`) SELL-side
  2× touch rates are **38.0%–45.4%** for makers and **30.9%–42.5%** for takers below 10c—**every
  band sits strictly below the 50% martingale barrier.** Makers beat takers by 3–9 points, which
  supports **1.1–1.3×** tick-spread capture (observed median exit of A4), *not* 2× take-profit rules.
  Scaling flipping to $1.35M (`0x4ffe49`, newly uncensored) compresses ROI to **0.7%** (Z = −9.0).
- *Against (deadline-capitulation fragility audit):*
  1. **Single-operator cluster, not multiple independent proofs:** Five robust deadline wallets
     (`0xf1f06f`, `0xfb81f2`, `0x2cde80`, `0x51727c` running `2024-12-29/31` -> `2025-12-10`, then
     rotating 8 hours later into `0xfd4263` from `2025-12-11` -> `2026-04-07`) share exact
     synchronized timestamps and represent **one operator**.
  2. **ROI decay & cessation:** Realised ROI decayed across the rotation from **100% / 64% / 50% /
     84%** (2025) down to **34.3%** (`0xfd4263`, Dec 2025–Apr 2026), and the operator **stopped
     completely in April 2026**—leaving zero evidence that the edge survived into late 2026.
  3. **Pre-`end_date` vs `0–24h` grace-window split:** 39–51% of cost sat in the `0–24h` post-`end_date`
     grace window, yet **strictly pre-`end_date` entries earned 64%–98% of total PnL at higher ROI
     (+48% to +123% pre-end; Z 6.6–12.4)** while grace-window ROI collapsed to +15.5% (`0xfd4263`)
     and +2.6% (`0x2cde80`). The pre-deadline capitulation mechanism was genuinely pre-`end_date`,
     but clearly decayed over time.

| Component | Recalibrated direction |
|---|---|
| Universe | Broad, binary preferred; deadline overlay restricted strictly to **pre-`end_date`** (`6–24h` before scheduled end, explicitly excluding post-`end_date` grace-window fills) |
| Signal | Flipper: structure filters only. Overlay: side down > 25% over 24h being dumped into the bid strictly before scheduled end |
| Entry | Resting bids only, 0.5–15c, small flat clips |
| Exit | Flipper: resting offer 1–2 ticks above entry (**1.1–1.3×**, not 2×). Overlay: hold, with strict adverse-selection cutoffs |
| Sizing & capacity | Flat $25–120 clips, $5–25k working capital (flipper ROI compresses toward < 1–5% above $30k concurrent) |
| First experiments | Queue-position replay of resting bids; **live/late-2026 regime test** of strictly pre-`end_date` deadline capitulation to test whether the post-April-2026 decay is permanent (crowding/bots) or reversible |

---

## Combined design worth theorising in Phase 4

**Fair-value-gated passive tail bidding.** Post resting bids at long-shot prices only where an
external fair value says the token is worth more than the bid (Theses 1 and 2 supply the fair
values, focused on 5–25c where weighted population returns are defensible), size by shrunk Kelly
with joint caps across correlated outcomes *and* weekly asset factors, hold by default, and exit
only when the bid exceeds fair value (or capture 1–2 ticks on non-conviction resting inventory).
This combines the verified traits of surviving accounts (passive entry, small diversified stakes,
external fair value) while avoiding the failure modes of both pure flippers (worthless unexited
inventory, <1% ROI at scale) and pure takers (paying the spread and drifting −8% to −24% in 24h).

## Directions that did not clear the bar

| Direction | Why not |
|---|---|
| Generic cheap YES in politics, elections, culture, tech | Negative in every view, unweighted and weighted |
| Outright NegRisk tails | −32% to −77% unw. / −20% to −90% w; profitable only via structural conversions (A10) |
| Long-dated long-shots (> 30d) | Worst horizon bucket in executed trades |
| Mechanical 2×–5× take-profit on taker *or* blind maker entries | Underperforms holding in paths; strictly pre-decision non-dust SELL-side 2× touch is < 50% in every band (31–49%) |
| Geopolitical catalyst swings | Works for two accounts via timing; category negative at resolution; top-heavy |
| Copying winner-board accounts | 6.4% robust directional (vs 8.7% activity-selected); median −20.1% without best event |
| Sports underdogs (moneylines & props) | Moneyline 15–25c +1.9% stratum-weighted (−56% to +99%); **uncensoring 69/71 truncated accounts confirmed zero large directional sports holders** (large sports accounts were two-sided MMs or <1% LS focus) |
| Cheap NO as a standalone rule | Unweighted trades vs stratum-weighted trades, paths, and cohort conflict |
| 5-minute crypto at the bell, in-play esports | Real but latency- and automation-bound, < $2.5k concurrent |

## Open questions to settle before or during Phase 4

1. Does a volatility-based touch model on crypto barriers stay positive out-of-sample across *quiet*
   regimes (`2026Q1`) as well as volatility spikes (`2026Q3`), and does the edge hold in 10–25c
   without relying on ≤5c lottery surges?
2. What are real queue-adjusted fill and 1.1–1.3× resale rates for resting bids from order-book
   snapshots (rather than executed fills alone)?
3. Why did the 5-wallet deadline-harvester cluster decay from 100% to 34% and stop in April 2026—was
   pre-`end_date` capitulation flow crowded out by automated bots in mid/late 2026?
4. Can weather-ladder fair-value models scale past ~$2–5k concurrent without hitting the 5.5% ROI
   compression observed in `0x6a8d17`?
