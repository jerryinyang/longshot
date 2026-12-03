# Stage 2: population-level long-shot economics on Polymarket

Supporting analysis for the registry and archetypes: what happens to long-shot buyers *in general*,
before looking for the exceptions. All tables are in `tables/`; intervals are 5th–95th percentile
**event-cluster** bootstraps (resampling `event_id` so correlated NegRisk siblings do not understate
uncertainty). Three independent views are used:

- **T** = sampled trades: 2,808 resolved markets (2,804 markets / 2,292 events after the ex-ante
  ≥ 10,000 share-volume filter, retaining 91.0% of BUY fills), 12.46M wallet-side fills, executed
  prices, hold-to-resolution counterfactual per fill (`07_calibration.py`). Both unweighted
  (equal-quota stratified) and stratum-weighted (`weight`-scaled) pooled estimates are reported.
- **C** = outcome-agnostic wallet cohort: 996 wallets (after deduplication, uncensoring, and MM /
  truncation flags), 431,580 clean long-shot positions over their complete histories, $104.0M cost,
  realised PnL including exits (`14_summary_tables.py`).
- **P** = price paths: 7,200 markets, one observation per market per horizon, equal market weight,
  not executable (`11_path_calibration.py`). Secondary.

## 1. Headline: the average long-shot buyer loses, and stratum-weighting makes the tail worse

**T, buy fills held to resolution** (`calib_band_role.csv`):

| Price band | Unweighted Maker ROI | Unweighted Taker ROI (net fee) | Stratum-weighted Maker ROI | Stratum-weighted Taker ROI (net fee) | Taker hit rate vs mean price (unw.) |
|---|---|---|---|---|---|
| < 0.5c | −42.7% (−78% to −0.3%) | −96.1% (−99% to −93%) | −55.6% (−84% to −20%) | −97.3% (−99% to −95%) | 0.0% vs 0.2% |
| 0.5–2c | −25.4% (−59% to +20%) | −27.9% (−64% to +19%) | −55.7% (−78% to −27%) | −20.6% (−63% to +31%) | 0.8% vs 1.1% |
| 2–5c | −44.4% (−65% to −23%) | −59.3% (−74% to −39%) | −59.6% (−75% to −39%) | −68.2% (−84% to −45%) | 1.4% vs 3.5% |
| 5–10c | −25.7% (−47% to −2%) | −42.5% (−60% to −24%) | −39.6% (−56% to −18%) | −51.8% (−68% to −29%) | 4.4% vs 7.6% |
| 10–15c | −5.8% (−32% to +27%) | −17.5% (−42% to +12%) | −21.9% (−46% to +5%) | −27.5% (−49% to +4%) | 10.6% vs 12.7% |
| 15–25c | +13.6% (−11% to +40%) | +2.3% (−22% to +29%) | +19.4% (−17% to +57%) | −15.5% (−41% to +22%) | 20.9% vs 20.2% |
| 25–50c | +8.6% (−3% to +20%) | +8.2% (−2% to +21%) | +6.8% (−6% to +19%) | +8.3% (−2% to +22%) | 42.9% vs 39.1% |
| 50–75c | −5.0% (−13% to +2%) | −7.2% (−14% to +1%) | −3.9% (−13% to +5%) | −7.1% (−17% to +4%) | 57.7% vs 61.6% |
| 90c+ | +0.9% (+0.3% to +1.4%) | +0.7% (+0.3% to +1.1%) | +1.1% (+0.6% to +1.6%) | +1.2% (+0.7% to +1.8%) | 98.9% vs 98.2% |

Event-clustered intervals exclude zero for takers below 0.5c, at 2–5c, at 5–10c, and at 90c+ (and
for stratum-weighted makers in every band below 10c). Stratum-weighting—which restores the true
universe shares of high-count `crypto_updown` and `sports` markets—deepens losses below 15c and
flips 15–25c taker ROI from +2.3% to **−15.5%**.

**C, realised including exits:** **−16.2%** on **$104.0M** across 996 wallets. By band: ultra −18.5%,
core −18.9%, near −13.2% (all intervals strictly below zero). Every category is negative in
aggregate; only 17–34% of wallets are profitable within any one category (`cohort_positions_category.csv`).

This matches the literature's central result and its magnitudes sit between the Kalshi and
Polymarket studies in the Stage 1 matrix.

## 2. What moves the sign

### 2.1 Passive versus aggressive entry
Makers beat takers in every long-shot band (by 11–53 points unweighted in `<0.5c`, `2–5c`, `5–10c`,
`10–15c`, `15–25c`; by 2–35 points weighted except `0.5–2c` where a few high-weight taker prints
narrow the gap). At position level (`sample_population_entry.csv`): mostly-maker positions −20.5%,
mostly-taker −34.2%. Forward mark-to-market (`ls_forward_drift_role.csv`): at 24 hours, maker
long-shot buys are marked flat at **0.0%** unweighted (−1.9% weighted) while taker buys drift to
**−7.5%** unweighted (−14.6% to 0.0%) and **−23.6%** stratum-weighted (−40.5% to −4.5%). Takers pay
the spread and immediately drift down; makers start with the spread and are flat afterwards. Passive
entry removes most of the friction, but does not by itself make the average long-shot profitable.

### 2.2 Binary versus NegRisk (multi-outcome)
The clearest structural split in the trade data (`ls_negrisk_band.csv`, event-clustered CIs):

| Band | Binary (unweighted) | Binary (stratum-weighted) | NegRisk (unweighted) | NegRisk (stratum-weighted) |
|---|---|---|---|---|
| < 0.5c | −88.6% (−98% to −76%) | −86.1% (−100% to −64%) | −67.7% (−90% to −31%) | −70.4% (−93% to −38%) |
| 0.5–2c | +21.2% (−48% to +127%) | −28.2% (−69% to +21%) | −57.5% (−84% to −26%) | −66.7% (−92% to −37%) |
| 2–5c | −26.8% (−57% to +13%) | −44.5% (−69% to −15%) | −76.8% (−89% to −57%) | −90.2% (−97% to −77%) |
| 5–10c | −23.2% (−46% to +5%) | −35.5% (−59% to −8%) | −50.7% (−74% to −15%) | −69.2% (−84% to −46%) |
| 10–15c | +13.0% (−25% to +54%) | −14.7% (−41% to +14%) | −53.1% (−69% to −32%) | −55.6% (−77% to −25%) |
| 15–25c | +28.8% (−2% to +59%) | +11.6% (−20% to +46%) | −32.1% (−58% to −0.5%) | −20.2% (−82% to +79%) |

Multi-outcome (NegRisk) long-shots are heavily overpriced in every band, both unweighted and
stratum-weighted. Binary long-shots at 15–25c are positive (+28.8% unweighted, +11.6% weighted,
both CIs spanning zero), while binary 10–15c flips from +13.0% unweighted to −14.7% once
stratum-weighted. Path data agree in direction at short horizons (`path_ls_negrisk_horizon.csv`).
In the wallet cohort the gap is smaller (`cohort_positions_nr_band.csv`), because cohort PnL
includes exits and NegRisk traders exit more.

### 2.3 Time to the scheduled end (ex-ante clock)
`ls_time_to_sched_end_role.csv`, ex-ante (`ttd_h > 0`) long-shot buys ≤ 25c (including the
`after sched. end` bucket transparently—these are pre-decision fills where the market's nominal
`end_date` passed before `event_finished_ts` / `closed_time_ts`):

| Time to scheduled end | Unweighted Maker | Unweighted Taker (net fee) | Weighted Maker | Weighted Taker (net fee) |
|---|---|---|---|---|
| > 30 days | −30.6% (−59% to +9%) | −45.1% (−69% to −12%) | −30.8% (−71% to +13%) | −51.3% (−78% to −16%) |
| 7–30 days | +10.7% (−28% to +52%) | +1.4% (−33% to +44%) | −19.0% (−52% to +20%) | −16.8% (−51% to +25%) |
| 1–7 days | +2.8% (−29% to +44%) | −8.8% (−42% to +32%) | −14.3% (−42% to +22%) | −12.2% (−45% to +35%) |
| 6–24 hours | +50.0% (+9% to +101%) | +29.9% (−9% to +74%) | +47.7% (−26% to +126%) | +24.7% (−44% to +96%) |
| < 6 hours | −5.1% (−36% to +29%) | −29.9% (−53% to +4%) | −5.8% (−40% to +32%) | −43.3% (−59% to −12%) |
| After sched. end (pre-decision) | −8.0% (−65% to +66%) | −9.3% (−59% to +64%) | +1.9% (−53% to +56%) | −17.1% (−59% to +43%) |

Long-dated long-shots (> 30 days) are the worst horizon in executed trades (both unweighted and
weighted), consistent with capital lockup. The final six hours are strongly negative for takers
(−29.9% unweighted, −43.3% weighted, CI strictly below zero). The 6–24 hour window is the best
bucket (+50.0% maker unweighted, +47.7% weighted, though the weighted event-clustered CI spans
zero). Pre-decision fills occurring after the nominal `end_date` (141/122 markets) are noisy and
negative on average for takers (−9.3% unweighted, −17.1% weighted).

### 2.4 Category
Hold-to-resolution, dollar-weighted (`ls_category_role.csv`, 76–243 markets per cell, event-clustered
CIs; stratum-weighted column reflects universe volume-tier weights within each category):

| Category | Unweighted Maker / Taker (net) | Stratum-weighted Maker / Taker (net) | Comment |
|---|---|---|---|
| Weather | +96.6% (+5% to +193%) / +87.1% | +6.9% (−41% to +59%) / −6.4% | Unweighted strength comes from larger weather markets ($0.2M each side); high-weight small weather markets pull weighted ROI near zero |
| Crypto, non-recurring (targets, launches) | +67.2% (−23% to +162%) / +77.9% | +29.4% (−21% to +79%) / +28.8% | Positive in both unweighted and weighted views, driven by 10–25c (+28% to +38% weighted; ≤ 0.5c −75%, 2–5c −8% weighted) |
| Crypto up/down (recurring) | +24.2% / +30.8% | −30.5% / −30.7% | Unweighted 10–25c positive, ≤ 5c near-total loss; stratum-weighted strongly negative across all bands |
| Finance / economics | +15.6% / +19.2% | +22.0% / +13.7% | Intervals span zero |
| Sports | +12.7% / −24.5% | +16.6% / −30.1% | Moneyline 15–25c +11.4% unw. / +1.9% weighted (−56% to +99%); ≤ 10c strongly negative; spreads & totals negative |
| Geopolitics | −17.5% / −46.2% | −13.3% / −43.6% | |
| Politics | −20.5% / −47.7% | −13.0% / −42.4% | Taker weighted CI strictly negative (−71% to −2%) |
| Culture | −27.4% / −20.4% | −41.4% / −42.0% | Below 10c heavily negative |
| Esports | −35.4% / −35.7% | −21.6% / −25.2% | |
| Elections | −36.8% / −72.9% (−88% to −50%) | −33.8% / −72.0% (−87% to −49%) | Below 5c near-total loss |
| Tech | −38.8% / −53.9% (−83% to −15%) | −31.2% / −43.9% (−74% to −3%) | |

**Key weighting correction:** weighting by universe stratum counts collapses the apparent population
edge in `weather` (+97%/+87% unweighted -> +7%/−6% weighted) and flips `crypto_updown` from
+24%/+31% to **−31%/−31%**. Only `crypto_other` (+29% both roles, CIs spanning zero) and
`finance_econ` (+22%/+14%) stay consistently positive under both unweighted and stratum-weighted
aggregation.

**And the wallet cohort still does not confirm any category as profitable for long-shot buyers as a
group:** weather −7.3%, non-recurring crypto −15.3%, recurring crypto up/down −40.4%, sports −13.4%,
finance −14.7%, geopolitics −3.9% (`cohort_positions_category.csv`). Even after recovering 69
previously truncated non-MM accounts, heavy long-shot buyers lost money in aggregate in every
category.

### 2.5 Side
`ls_label_role.csv`: unweighted cheap NO +11.4% (maker) / −8.7% (taker net) vs cheap YES −7.5% /
−22.1% and named outcomes −8.5% / −15.8%. Once stratum-weighted, cheap NO drops to **−23.2%**
(maker) / **−15.8%** (taker), while cheap YES is −8.2% / −44.2%. Path data show no YES/NO
difference once the clock is ex-ante, and the wallet cohort shows YES −11.8%, NO −20.5%, named
−24.5%. **Not established.**

### 2.6 Size of clip and of market
- Clip size (`ls_clipsize_role.csv`): taker ROI improves from −26.9% (< $10) to −13.3% (> $1k)
  unweighted (weighted: −29.8% to −33.4%); maker improves from −19.1% to −0.5% unweighted (+23.8%
  weighted, CI spanning zero). Larger taker clips still lose.
- Stake per position (C, `cohort_positions_stake_tier.csv`): **−8.2%** for $10–100, **−10.4%** for
  $100–1k, **−15.3%** for $1k–10k, **−26.6%** above $10k (every interval strictly below zero). Large
  directional long-shot bets do worst.
- Market volume (`ls_tier_role.csv`): worst in the smallest markets (−36% to −54% below 30k; −30%
  to −38% at 30–100k; weighted −41% to −66%), best at 0.3–3M for makers (+3% to +11% unweighted).

## 3. Holding versus exiting

### 3.1 What exiters got
Trade sample, clean long-shot positions (`sample_population_exit_mode.csv`):

| Exit mode | Positions | Stake | Realised ROI | Hold counterfactual |
|---|---|---|---|---|
| Sold ≥ 90% before resolution | 58,077 | $9.2M | **+13.5%** | −3.8% |
| Sold 10–90% | 9,952 | $4.1M | −31.7% | −62.4% |
| Held | 48,048 | $9.6M | −66.2% | −66.9% |

Exit mode is endogenous (winners and rising tokens get sold; dead tokens get held). What the table
does show is that sold positions had near-zero hold value (−3.8%), and selling them realised +13.5%.
In the wallet cohort (`cohort_positions_exit_mode.csv`), 73,900 positions that resolved to zero were
nevertheless exited at a profit (ROI +59.8% on $11.3M), and 21,903 winners were sold early for +268%
against +627% if held.

### 3.2 Maximum favourable excursion (pre-decision, non-dust) and the martingale bound
- **P**, enter the first time a side prints in the band with ≥ 3 days to scheduled end
  (`path_expansion_rules.csv`): probability of later reaching 2× entry is 39–46%, 3× 28–32%,
  5× 16–21%. A sell-all-at-2× rule returned −14% (2–5c), −5% (5–10c), +2% (10–20c) against
  hold-to-resolution of +20%, +27%, +15% on the same (optimistic, non-executable) entries. Fixed
  take-profit targets **underperform holding** in path data, because winners jump through the target.
- **T**, maximum later trade price after an actual buy fill ≥ $10, restricted strictly to
  **pre-decision (`ttd_h > 0`) AND non-dust (`usd >= 10`)** future prints (`ls_mfe_band_role.csv`):

| Band | Maker: 2× all prints / SELL prints | Taker: 2× all prints / SELL prints | Won at resolution (maker / taker) |
|---|---|---|---|
| < 0.5c | 44.3% / **38.0%** | 38.0% / **30.9%** | 0.2% / 0.0% |
| 0.5–2c | 46.9% / **41.9%** | 40.7% / **36.8%** | 1.3% / 1.0% |
| 2–5c | 46.6% / **43.9%** | 37.5% / **35.2%** | 2.6% / 1.8% |
| 5–10c | 47.0% / **45.4%** | 44.2% / **42.5%** | 6.2% / 5.3% |
| 10–15c | 42.9% / **41.7%** | 40.7% / **39.9%** | 11.2% / 10.5% |
| 15–25c | 50.2% / **48.5%** | 50.4% / **48.2%** | 21.6% / 19.9% |

  **Crucial correction:** once post-decision prints and sub-$10 dust prints are removed, **no band
  below 15c exceeds the 50% martingale barrier—and on executable SELL-side prints, every single band
  from `<0.5c` through `15–25c` sits strictly below 50% (30.9%–48.5%).** Passive makers still beat
  takers by 3–9 percentage points on 2× touch rates below 10c because they buy on the bid rather
  than crossing the spread, which explains why penny-tick flippers (Archetype A4) survive by taking
  **1.1–1.3×** (one or two ticks above entry), *not* by chasing 2× take-profit targets.

Reading the two together: **mechanical 2× take-profit rules do not beat the martingale bound on
either taker or maker entries; profitable flippers earn a small tick-level spread (1.1–1.3×) from
passive entry, not convexity above 50%.**

## 4. Summary against the Stage 1 hypotheses

| ID | Hypothesis | Result |
|---|---|---|
| S1 | Taker buys ≤ 10c lose after fees | **Supported.** −28% to −96% unweighted; −21% to −97% weighted |
| S2 | Maker > taker at the same price | **Supported** in every band (5–53 points unweighted); makers still negative below 10c |
| S3 | Sign differs by category | **Mixed once weighted.** Unweighted trades show weather, crypto, finance ≥ 0; stratum-weighted trades keep only non-recurring crypto (+29%) and finance (+14–22%) positive, while collapsing weather (+7%/−6%) and flipping crypto up/down negative (−31%); **not confirmed in wallet-cohort realised PnL** (all categories negative) |
| S4 | Cheap NO > cheap YES | **Mixed / not established.** Unweighted trades yes; weighted trades, paths, and cohort conflict |
| S5 | Overpricing grows with time to resolution | **Supported in trades** (> 30d worst in both unweighted and weighted views); not visible in path snapshots |
| S6 | NegRisk long-shots worse than binary | **Supported** in trades at every band, unweighted and weighted |
| S7 | Post-decision fills are a different trade | **Supported.** 7.5% of positions, 10.1% of stake; erratic category-specific outcomes |
| S8 | Take-profit does not beat hold under near-martingale prices | **Supported.** Mechanical 2× targets underperform in path data, and strictly pre-decision non-dust SELL-side 2× touch rates are below 50% in every band (31–49%) for both makers and takers; flippers rely on 1.1–1.3× spread capture |
| S9 | Larger clips are more informed | **Weak.** Less negative unweighted, still negative for takers at every clip size |
| S10 | Worse in the highest-volume markets | **Not supported.** Worst in the smallest markets (< 100k volume) |
