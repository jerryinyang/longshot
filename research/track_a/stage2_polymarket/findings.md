# Track A — Stage 2: Polymarket empirical study (80¢–99.5¢ favorites)

Every number below is read from a CSV in `tables/` by `scripts/render_track_a.py` (edit the `.tmpl`, not this file).
Data: Cycle 1 stratified tape — 2,808 resolved markets (12 categories × 6 volume tiers), 12.46M wallet-side fills,
both feeds pulled in full, no truncated market; entries 2024-11 → 2026-12. Code: `src/longshot/track_a/`.

**Definitions.** A *favorite fill* is a BUY fill at 80¢–99.5¢ held to resolution. `ROI net` = Σpnl / Σcost after the
market's taker fee schedule (makers pay 0). `Yield` = 365 × Σpnl / Σ(cost × lock days): annualized net return per
USDC-day locked, where lock runs from the fill to the realised resolution (`closedTime`). Lock is split into
*pre-end* (before the scheduled `endDate`) and *settlement lag* (after it). Strata use only ex-ante clocks
(`gameStartTime` for sports/esports, scheduled `endDate` otherwise). CIs: Owen two-way cluster bootstrap over
canonical event × settlement week, 2,000 draws. `unweighted` = equal-quota sample; `stratum-weighted` = scaled to the
497k-market universe.

## 1. Population calibration

Symmetric exclusions (applied before looking at outcomes): 330
fills at/after the realised close (330 winners,
0 losers — a market cannot print after close on the
losing side at ≥80¢, so this cut can only remove winners; it lowers measured ROI) and
0 fills without a scheduled clock.

### 1.1 By band (all categories, makers + takers)

| Band | Weighting | Markets | USD | Avg price | Hit rate | ROI net | 95% CI | P(ROI>0) | Lock d | pre-end d | settle-lag d | Yield (ann.) | 95% CI | Yield, 1-day floor |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 80–85¢ | unweighted | 2,023 | $31.97M | 0.822 | 78.2% | -5.02% | -19.50% … +6.95% | 0.26 | 25.4 | 20.0 | 5.4 | -72.2% | -378.8% … +129.9% | -71.4% |
| 85–90¢ | unweighted | 2,150 | $42.75M | 0.872 | 89.3% | +2.34% | -6.96% … +8.35% | 0.73 | 25.3 | 21.6 | 3.6 | +33.7% | -115.0% … +145.7% | +33.5% |
| 90–95¢ | unweighted | 2,392 | $60.12M | 0.923 | 94.3% | +2.12% | -2.31% … +4.96% | 0.87 | 23.6 | 21.7 | 1.9 | +32.8% | -42.1% … +92.2% | +32.6% |
| 95–98¢ | unweighted | 2,548 | $68.02M | 0.965 | 98.1% | +1.60% | -0.17% … +2.64% | 0.96 | 18.1 | 16.7 | 1.4 | +32.3% | -3.5% … +70.5% | +32.0% |
| 98–99.5¢ | unweighted | 2,740 | $92.27M | 0.989 | 99.1% | +0.15% | -1.13% … +0.75% | 0.67 | 13.1 | 12.1 | 1.0 | +4.1% | -35.9% … +23.1% | +4.0% |
| 80–85¢ | stratum-weighted | 2,023 | $1,915.03M | 0.821 | 75.3% | -8.60% | -33.23% … +7.78% | 0.24 | 5.2 | 3.9 | 1.3 | -599.0% | -3849.4% … +722.2% | -530.4% |
| 85–90¢ | stratum-weighted | 2,150 | $2,066.20M | 0.872 | 90.6% | +3.67% | -3.36% … +8.59% | 0.87 | 6.2 | 5.1 | 1.0 | +216.7% | -229.5% … +670.6% | +195.9% |
| 90–95¢ | stratum-weighted | 2,392 | $2,905.61M | 0.922 | 95.5% | +3.51% | -0.93% … +6.12% | 0.95 | 6.0 | 5.5 | 0.6 | +212.5% | -47.1% … +500.5% | +192.7% |
| 95–98¢ | stratum-weighted | 2,548 | $3,099.40M | 0.963 | 98.5% | +2.20% | +0.29% … +3.27% | 0.98 | 5.3 | 4.9 | 0.4 | +152.2% | +16.9% … +344.0% | +136.7% |
| 98–99.5¢ | stratum-weighted | 2,740 | $4,141.20M | 0.988 | 99.2% | +0.34% | -0.80% … +0.97% | 0.78 | 3.7 | 3.5 | 0.3 | +33.0% | -78.6% … +123.7% | +27.8% |
| **80–90¢** | unweighted | 2,252 | $74.80M | 0.850 | 84.4% | -0.80% | -11.96% … +7.20% | 0.47 | 25.3 | 20.9 | 4.4 | -11.6% | -194.2% … +128.4% | -11.5% |
| **80–90¢** | stratum-weighted | 2,252 | $3,983.97M | 0.847 | 83.0% | -2.23% | -17.24% … +7.68% | 0.43 | 5.7 | 4.5 | 1.2 | -141.9% | -1550.3% … +635.4% | -127.1% |
| **90–99.5¢** | unweighted | 2,791 | $220.33M | 0.963 | 97.4% | +1.13% | -0.69% … +2.41% | 0.90 | 17.5 | 16.2 | 1.4 | +23.6% | -14.6% … +55.3% | +23.3% |
| **90–99.5¢** | stratum-weighted | 2,791 | $10,143.50M | 0.961 | 97.9% | +1.81% | +0.14% … +3.11% | 0.98 | 4.9 | 4.5 | 0.4 | +136.2% | +8.3% … +293.8% | +120.3% |

Reading: **the favorite edge starts at ~85–90¢ and is only statistically separated from zero for 90¢+ on the
stratum-weighted table** (ROI +1.81%,
CI +0.14% … +3.11%);
unweighted it is +1.13% with a CI that includes zero.
80–85¢ is negative on both tables. 98–99.5¢ carries almost no per-trade edge
(+0.15%).
Stratum-weighted annualized yields are dominated by 5-minute crypto up/down markets (lock of minutes); the
"1-day floor" column, which charges at least one day of lock per trade, is the usable figure.
Settlement lag is a minority of total lock: 1.4 of
17.5 days (unweighted, 90¢+); removing it entirely would lift the
90¢+ unweighted yield from 23.6% to
25.6%.

### 1.2 Maker vs taker (90¢+ bands)

| Band | Role | Weighting | ROI net | 95% CI | Fee drag | Yield (ann.) |
|---|---|---|---|---|---|---|
| 90-95¢ | maker | unweighted | +2.73% | -1.43% … +5.36% | 0.00% | +38.7% |
| 90-95¢ | taker | unweighted | +1.51% | -4.05% … +4.70% | 0.09% | +25.7% |
| 95-98¢ | maker | unweighted | +1.63% | -0.41% … +2.83% | 0.00% | +35.0% |
| 95-98¢ | taker | unweighted | +1.58% | -0.17% … +2.60% | 0.04% | +30.2% |
| 98-99.5¢ | maker | unweighted | +0.11% | -1.62% … +0.90% | 0.00% | +4.7% |
| 98-99.5¢ | taker | unweighted | +0.18% | -0.82% … +0.79% | 0.01% | +3.8% |
| 90-95¢ | maker | stratum-weighted | +4.34% | +0.20% … +6.79% | 0.00% | +244.1% |
| 90-95¢ | taker | stratum-weighted | +2.71% | -2.31% … +5.67% | 0.26% | +177.2% |
| 95-98¢ | maker | stratum-weighted | +2.28% | -0.27% … +3.67% | 0.00% | +161.0% |
| 95-98¢ | taker | stratum-weighted | +2.14% | +0.49% … +3.03% | 0.13% | +144.8% |

Makers out-earn takers at 90–95¢, but the gap is inside the CIs; historical fee drag on these fills was small because
most sampled fills pre-date fees (see §1.5).

### 1.3 Category (90–99.5¢, unweighted | stratum-weighted)

| Category | Markets | ROI net (unw.) | 95% CI | Yield 1-d floor (unw.) | Losing mkts | ROI net (weighted) | 95% CI |
|---|---|---|---|---|---|---|---|
| crypto_other | 251 | -2.30% | -14.60% … +3.08% | -54.5% | 24 | -0.78% | -7.98% … +2.78% |
| crypto_updown | 81 | +1.00% | -5.99% … +3.81% | +363.2% | 11 | +2.23% | -0.45% … +3.32% |
| culture | 249 | +2.63% | -1.01% … +3.59% | +73.6% | 43 | +1.70% | -2.94% … +3.34% |
| elections | 252 | +2.01% | -3.33% … +4.61% | +23.2% | 34 | +2.31% | -2.07% … +4.66% |
| esports | 250 | +1.36% | -6.28% … +4.66% | +495.7% | 20 | +0.82% | -7.57% … +4.44% |
| finance_econ | 250 | +1.00% | -3.25% … +3.14% | +13.5% | 43 | +0.35% | -3.67% … +2.63% |
| geopolitics | 252 | +2.43% | -3.27% … +4.66% | +56.4% | 35 | +2.30% | -3.74% … +4.64% |
| other | 249 | +0.70% | -4.68% … +2.19% | +9.4% | 44 | +0.52% | -3.60% … +2.35% |
| politics | 250 | +2.40% | -2.20% … +4.87% | +73.7% | 28 | +1.64% | -2.41% … +3.79% |
| sports | 250 | +2.85% | -2.81% … +5.44% | +610.1% | 28 | +2.79% | -0.98% … +5.00% |
| tech | 249 | +1.25% | -3.90% … +3.32% | +23.4% | 37 | +1.12% | -3.24% … +3.25% |
| weather | 208 | -4.59% | -18.64% … +1.51% | -76.1% | 43 | -3.36% | -12.42% … +1.64% |

**Weather and crypto price targets are negative at 90¢+ on both weightings**; these are continuously observed
processes where a 95¢ favorite can still be crossed. No single category has a CI strictly above zero.

### 1.4 Structure and ex-ante time to scheduled end (90–99.5¢)

| Stratum | Weighting | Markets | ROI net | 95% CI | P(ROI>0) | Lock d | Yield (ann.) | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Binary | unweighted | 1,436 | +0.49% | -2.64% … +2.54% | 0.68 | 14.7 | +12.2% | -84.7% … +75.5% |
| NegRisk | unweighted | 1,355 | +1.95% | +0.55% … +2.87% | 0.99 | 21.1 | +33.7% | +9.2% … +64.6% |
| Binary | stratum-weighted | 1,436 | +1.38% | -0.98% … +2.99% | 0.89 | 3.4 | +146.4% | -111.7% … +441.4% |
| NegRisk | stratum-weighted | 1,355 | +2.91% | +1.14% … +4.05% | 1.00 | 8.4 | +125.8% | +36.6% … +302.3% |
| After scheduled clock | unweighted | 1,157 | +0.18% | -3.06% … +2.54% | 0.60 | 2.9 | +22.4% | -488.9% … +387.2% |
| < 6h | unweighted | 761 | -0.89% | -12.91% … +3.78% | 0.52 | 0.5 | -620.7% | -9261.9% … +3798.4% |
| 6–24h | unweighted | 834 | +0.09% | -5.15% … +3.26% | 0.54 | 1.1 | +30.7% | -1681.2% … +1181.6% |
| 1–3d | unweighted | 966 | +1.03% | -2.89% … +2.90% | 0.80 | 2.5 | +153.0% | -376.3% … +480.2% |
| 3–7d | unweighted | 1,017 | +2.32% | +0.47% … +3.90% | 0.99 | 4.9 | +172.1% | +31.9% … +319.0% |
| 7–30d | unweighted | 1,016 | +0.64% | -3.92% … +3.08% | 0.69 | 14.9 | +15.7% | -104.7% … +76.4% |
| > 30d | unweighted | 922 | +2.76% | +0.79% … +3.98% | 1.00 | 48.3 | +20.9% | +5.8% … +34.6% |
| After scheduled clock | stratum-weighted | 1,157 | +0.46% | -3.16% … +2.99% | 0.66 | 0.5 | +305.0% | -2392.3% … +3202.5% |
| < 6h | stratum-weighted | 761 | +2.68% | +0.28% … +3.98% | 0.98 | 0.1 | +13160.3% | +1284.6% … +27449.6% |
| 6–24h | stratum-weighted | 834 | +2.22% | -3.98% … +5.19% | 0.82 | 0.8 | +1035.1% | -1793.9% … +2311.7% |
| 1–3d | stratum-weighted | 966 | +1.84% | -1.63% … +3.75% | 0.89 | 2.2 | +310.3% | -286.4% … +650.4% |
| 3–7d | stratum-weighted | 1,017 | +2.48% | -1.50% … +4.36% | 0.93 | 4.7 | +194.2% | -113.8% … +402.6% |
| 7–30d | stratum-weighted | 1,016 | +1.31% | -4.42% … +3.56% | 0.79 | 15.1 | +31.6% | -109.7% … +89.7% |
| > 30d | stratum-weighted | 922 | +2.84% | +1.51% … +3.97% | 1.00 | 44.9 | +23.0% | +11.9% … +37.1% |

NegRisk 90¢+ favorites (mostly NO on one leg of a multi-outcome event) are the cleanest positive stratum: CI strictly
above zero on both weightings. By horizon, >30d and 3–7d are positive with CIs above zero (unweighted); buying
*after* the scheduled clock (the settlement-window trade) and inside the last 24h is ≈ 0 with wide CIs on the unweighted table
(the stratum-weighted < 6h row is positive only because it is dominated by minutes-long crypto up/down markets). The >30d edge
is real per trade but, spread over a long lock, is among the lowest positive yields in the table — consistent with a
time-value discount rather than mispricing.

### 1.5 Fee regime and stability over time (90–99.5¢)

| Stratum | Weighting | ROI net | 95% CI | Fee drag |
|---|---|---|---|---|
| fee_free | unweighted | +1.03% | -1.28% … +2.60% | 0.00% |
| fee_market | unweighted | +1.32% | -2.20% … +2.99% | 0.06% |
| fee_free | stratum-weighted | -0.13% | -4.12% … +2.56% | 0.00% |
| fee_market | stratum-weighted | +2.63% | +0.97% … +3.79% | 0.11% |

Quarter of entry (unweighted): 2025Q3 +1.75%,
2025Q4 +1.16%,
2026Q1 +1.39%,
2026Q2 +1.76%,
2026Q3 -1.93%,
2026Q4 +2.64%.
One of these six quarters is negative (2026Q3) and none of the six has a CI strictly above zero. The edge is small relative
to its quarter-to-quarter variation.

### 1.6 Market-level check at an ex-ante snapshot

Equal-weighting one favorite per market at the last 3-hour price bucket ≥ 24h before the scheduled clock
(7,200-market price-path sample, favorites priced 90–99.5¢): the realised upset rate **exceeds** the implied one in
weather (10.0% vs 4.2%),
sports (10.9% vs 5.3%),
crypto targets (4.5% vs 2.7%)
and finance (5.1% vs 3.4%),
and is below it in tech (0.5% vs 2.4%),
culture (1.7% vs 3.0%)
and "other" (0.7% vs 3.2%).
The dollar-weighted fill table and the market-equal snapshot table agree on the sign by domain: the favorite edge is a
property of discrete-event markets, not of favorites in general.

## 2. The 90¢+ left-tail autopsy

Population (outcome-blind): 2,791 sampled markets with at least one BUY fill at ≥90¢.
In 454 of them the eventual loser was bought at ≥90¢
(234 with ≥ $500 at stake; stratum-weighted material upset rate
4.7%). Dollars bought at ≥90¢ on a loser:
$5.56M of $220.33M
(2.52%). Every upset market is listed with its features in
`tables/autopsy_markets.csv`; classes are rule-based (thresholds in `autopsy.py`) and the 169 material
non-sports rows were read individually.

| Plan class | Failure mode | Markets | Loser USD at ≥90¢ | Share of loss | Removed by A1 ex-ante filter |
|---|---|---|---|---|---|
| genuine live reversal | Price path crossed a barrier / strike (crypto, commodities, equities, "largest company") | 62 | $2,056,120 | 37.0% | 84.1% |
| genuine live reversal | Counted / measured process landed elsewhere (tweet counts, views, temperature, vote-share bins) | 67 | $803,913 | 14.5% | 73.9% |
| genuine live reversal | In-play sports / esports comeback | 35 | $508,460 | 9.1% | 100.0% |
| genuine live reversal | Pre-game sports upset | 4 | $4,484 | 0.1% | 100.0% |
| breaking news or event shock | Discrete news / event shock ("by date X" event happened, announcement, verdict) | 80 | $729,671 | 13.1% | 69.5% |
| oracle dispute or ambiguity | UMA dispute recorded on the market | 18 | $771,602 | 13.9% | 99.0% |
| oracle dispute or ambiguity | Bought after the scheduled end and still lost (late data, wording, resolution surprise) — no dispute flag | 33 | $682,072 | 12.3% | 99.8% |
| thin book stale print | Thin / stale print (< $100, or ≤ 2 fills and < $500) | 155 | $4,361 | 0.1% | 100.0% |

Findings:
1. **Oracle and post-deadline resolution risk is a quarter of the left tail** and it is concentrated in exactly the
   trade the "settlement-delay arbitrage" archetype makes: buying 95–99¢ after the scheduled end. A pre-scheduled-only
   entry rule removes essentially all of it.
2. **Continuously observed processes** (price paths, counters, temperatures) are half of the loss dollars. They are not
   "surprises": the favorite was priced on distance-to-barrier and the barrier was crossed.
3. **Thin prints are numerous but economically irrelevant** (a third of upset markets, a rounding error in dollars).

### 2.1 What is filterable ex ante (fill-level, applied identically to winners and losers)

Rules use only ex-ante fields; `train` = entries before 2026-03-01, `test` = on/after. "Loss removed" and "win profit
removed" are both shown so the cost of each rule is visible.

| Rule (90–99.5¢ fills) | Period | USD kept | Losing mkts | Loss USD removed | Win profit removed | ROI net | 95% CI | Yield (ann.) | 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| `R0_none(all 90-99.5c)` | all | 100.0% | 454 | 0.0% | 0.0% | +1.13% | -0.69% … +2.41% | +23.6% | -14.6% … +55.3% |
| `R1_excl_weather_crypto` | all | 82.6% | 359 | 38.4% | 14.9% | +1.88% | +0.44% … +2.91% | +38.2% | +8.7% … +69.8% |
| `R2_excl_price_path_and_measured_types` | all | 60.4% | 254 | 52.9% | 35.7% | +1.92% | -0.04% … +3.16% | +41.5% | -0.7% … +79.2% |
| `R3_negrisk_only` | all | 43.9% | 202 | 75.9% | 60.0% | +1.95% | +0.55% … +2.87% | +33.7% | +9.2% … +64.6% |
| `R6_no_post_sched` | all | 82.3% | 374 | 23.1% | 16.8% | +1.34% | -0.81% … +2.65% | +23.6% | -15.0% … +53.3% |
| `R4_tts>=24h(pre-scheduled only)` | all | 70.5% | 323 | 42.8% | 29.1% | +1.63% | -0.48% … +2.87% | +24.8% | -7.4% … +50.8% |
| `R7_stable72h(lo72>=0.85)` | all | 56.2% | 141 | 63.4% | 50.1% | +1.60% | -0.84% … +2.85% | +22.3% | -12.4% … +45.8% |
| `R9_cumvol>=10k_shares` | all | 97.0% | 248 | 8.2% | 3.3% | +1.26% | -0.76% … +2.50% | +26.9% | -17.4% … +60.2% |
| `R12_price>=0.95` | all | 72.7% | 281 | 61.2% | 58.0% | +0.76% | -0.57% … +1.53% | +18.3% | -14.4% … +42.6% |
| `R14_maker_only` | all | 47.0% | 285 | 52.5% | 50.0% | +1.34% | -0.66% … +2.67% | +30.4% | -16.7% … +69.0% |
| `C2=R1+R4+R7+R9` | all | 38.1% | 41 | 86.2% | 64.0% | +2.54% | +1.21% … +3.38% | +30.3% | +13.8% … +49.9% |
| `C2=R1+R4+R7+R9` | train | 38.2% | 28 | 81.6% | 64.2% | +2.09% | -0.40% … +3.45% | +27.5% | -5.3% … +58.2% |
| `C2=R1+R4+R7+R9` | test | 38.0% | 13 | 91.6% | 63.9% | +3.05% | +2.38% … +3.99% | +32.8% | +21.3% … +63.5% |
| `C3=C2+R2` | train | 25.1% | 17 | 88.3% | 75.1% | +2.32% | -0.93% … +3.90% | +28.4% | -10.4% … +66.7% |
| `C3=C2+R2` | test | 20.7% | 6 | 99.7% | 79.7% | +3.68% | +2.93% … +4.70% | +36.3% | +20.7% … +73.1% |
| `C5=C2+R15(tts<=30d)` | train | 23.1% | 15 | 90.4% | 79.4% | +2.10% | -0.82% … +3.79% | +68.3% | -25.2% … +139.5% |
| `C5=C2+R15(tts<=30d)` | test | 22.7% | 9 | 92.0% | 80.9% | +2.30% | -0.09% … +4.04% | +60.9% | -2.1% … +129.6% |
| `C7=C2+R14(maker)` | train | 15.8% | 28 | 92.5% | 83.1% | +2.58% | +0.09% … +3.99% | +40.5% | +1.1% … +75.4% |
| `C7=C2+R14(maker)` | test | 17.9% | 11 | 95.6% | 80.0% | +3.63% | +2.94% … +4.66% | +37.7% | +25.2% … +73.9% |

**C2** — exclude weather and crypto price markets; enter only ≥ 24h before the scheduled clock; the bought token must
not have traded below 85¢ in the previous 72h; ≥ 10k shares already traded — removes
86.2% of 90¢+ loss dollars at the cost of
64.0% of winners' profit, and is positive in both halves, but the
train-period CI still touches zero (-0.40%). This is a statement about
**fills that happened** (any maker or taker); whether a new participant can obtain those fills is a separate question
answered by the causal replay (`experiments/A1_yield_engine_replay/FINDINGS.md`) — and the answer there is materially
worse. Caveat: the category exclusion in R1 was motivated by the full-sample table in §1.3, so only the *test-period
rows of rules that do not depend on R1's choice* are strictly out-of-sample; R1 improves ROI in the train half alone
(+1.79% vs +0.98%).

## 3. Parlay / synthetic long-shot audit

### 3.1 Native combos
Polymarket has two native multi-leg products. (a) The RFQ combo builder (`comboStatus` on single markets) has no
public quote or fill feed and could not be audited. (b) Pre-packaged CLOB combo markets ("… Combo", "… Parlay",
tags `parlay`/`parlays`): 587 resolved combo markets in
191 events, $22.62M of BUY fills, all trades pulled untruncated.

| Combo BUY fills | Markets | USD | Avg price | Hit rate | ROI net | 95% CI |
|---|---|---|---|---|---|---|
| YES (all legs hit), < 5¢ | 487 | $95,765 | 0.014 | 0.3% | -81.2% | -99.8% … -37.5% |
| YES, 5–15¢ | 372 | $172,716 | 0.089 | 4.3% | -51.3% | -93.7% … +37.3% |
| YES, 15–30¢ | 283 | $527,914 | 0.219 | 11.2% | -48.8% | -85.7% … +40.4% |
| YES, 30–70¢ | 246 | $2,342,990 | 0.486 | 47.8% | -1.8% | -59.5% … +68.1% |
| NO (any leg fails), 85–95¢ | 363 | $1,453,710 | 0.908 | 96.0% | +5.7% | -1.3% … +9.5% |
| NO, 95–99.5¢ | 467 | $3,454,250 | 0.978 | 99.5% | +1.8% | +0.5% … +2.5% |
| All YES buys | 587 | $10,688,800 | 0.435 | 41.8% | -3.9% | -38.8% … +20.0% |
| All NO buys | 587 | $11,927,900 | 0.544 | 56.9% | +4.4% | -18.0% … +29.7% |

Buyers of the long-shot (all-legs-hit) side of packaged combos lost heavily below 30¢ — the realised "vig" of the
native long-shot parlay. The favorite side of the same markets (NO at 95–99.5¢) earned a small positive ROI with a CI
above zero. Open combo books are thin: of 103 open combo markets only
34 show a live two-sided quote with resting liquidity (median quoted spread
0.019, median Gamma liquidity $21,483); on the
30 quoted combos whose long-shot side is under 30¢ the median spread is
52.3% of that side's price.

### 3.2 Cross-event dependence of simultaneous 90¢+ favorites
Unit: one favorite per market at T−24h (as in §1.6). Pairwise excess upset correlation ρ is the mean product of
standardised upset residuals over pairs in the same cluster; "joint-win lift" is P(both win) / product of implied
marginals.

| Cluster | Pairs | ρ upset | 95% CI | Joint-win rate | Product of marginals | Lift | 95% CI |
|---|---|---|---|---|---|---|---|
| Same event | 465 | 0.172 | 0.012 … 0.736 | 97.8% | 93.5% | 1.047 | 0.984 … 1.066 |
| Same scheduled day × category | 6,164 | 0.018 | -0.000 … 0.129 | 95.8% | 94.4% | 1.015 | 1.004 … 1.032 |
| Same scheduled week × category | 8,910 | 0.014 | 0.001 … 0.062 | 95.1% | 94.3% | 1.009 | 0.977 … 1.020 |
| Same scheduled week, any category | 32,821 | 0.008 | -0.000 … 0.019 | 93.6% | 94.0% | 0.995 | 0.956 … 1.016 |

Upsets cluster weakly but measurably: the variance of weekly upset counts is
1.63× the independent-Bernoulli variance (weekly × category:
1.20×); the worst week×category cluster lost
33.3% of its favorites. For A1 this justifies cluster caps; for A2 the
joint-win lift over the product of marginals is a few percent at most
(1.015 same day × category) — the same order as, or smaller
than, the combo taker fee plus RFQ spread, and it is exactly what a combo quoter prices. **No evidence of a
correlation edge larger than the vig.**

## 4. Wallet reverse-engineering
**Cohorts (kept separate throughout).** *Sample cohort* — outcome-agnostic: of 306,921
wallets with any 85–99.8¢ buy in the sampled tape, 449 qualify on
activity alone (≥ 8 events, ≥ $10k, favorite focus ≥ 50%, low two-sidedness and sell ratio);
300 were taken round-robin across categories. *Seed cohort* —
150 wallets from the biggest-winners boards whose winning position paid ≤ 1.25× (selected on a win:
discovery aid only, never pooled into base rates).

**Coverage.** Full position histories were pulled for all 450 wallets with a 400-page cap per status;
0 hit the cap (no left-censoring). 433
have resolved favorite positions (avg entry 85–99.8¢) in the Gamma catalogue; the median wallet has
82.9% of its favorite cost in catalogued resolved markets (the rest is open or outside the
catalogue and is excluded for winners and losers alike). Positions are de-duplicated on (queried wallet, proxy wallet,
token) with `status` dropped; outcomes come from Gamma's resolved outcome, not from REDEEM activity; capital is
released at the actual exit / REDEEM time, or at resolution for unredeemed losers.

**Screens.** 185 wallets hold both outcomes in > 30% of their cost (market makers / structural) and
16 + 12 have low favorite focus or too little history;
220 pass. For those, CONVERSION / SPLIT / MERGE activity was paginated to the end
(0 truncated): 39 have converted + split USDC above 10%
of favorite cost and are reported as *structural*, separately from *directional* accounts.
34 wallets share an identical first-entry day and last-event day with another wallet in the pull
(possible common operators; flagged in `wallet_registry.csv`, not merged).

### 4.1 Base rates (screen-passing wallets, favorite book only, resolved positions)

`Robust` = profitable, ≥ 10% annualized return on exit-adjusted peak concurrent capital, ≥ 3 quarters with ≥ 60% of
them positive, max drawdown ≤ 50% of peak capital.

| Cohort | Subset | Wallets | Favorite cost | Pooled ROI | Profitable | ≥ 10% ann. on peak capital | Robust (n) | Robust (share) | Median ann. return on peak | 75th pct | Median peak capital | Median lock d | Median settle-lag d | Median max DD / peak |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sample | directional | 160 | $630.19M | +0.60% | 72.5% | 31.2% | 41 | 25.6% | +4.5% | +14.3% | $161,462 | 10.4 | 1.1 | 9.4% |
| sample | structural | 37 | $435.24M | +1.33% | 83.8% | 24.3% | 8 | 21.6% | +4.6% | +9.3% | $576,300 | 27.5 | 1.8 | 1.3% |
| seed | directional | 21 | $88.65M | +1.99% | 81.0% | 38.1% | 5 | 23.8% | +6.9% | +23.3% | $760,729 | 18.0 | 1.6 | 0.9% |
| seed | structural | 2 | $0.67M | +0.79% | 100.0% | 50.0% | 0 | 0.0% | +23.7% | +33.5% | $52,867 | 1.8 | 1.4 | 1.7% |

In the outcome-agnostic cohort, dedicated favorite buyers are mostly profitable but **the median account earns
4.5% a year on its peak capital** — about the
risk-free rate — on a pooled ROI of +0.60%.
31.2% clear the 10% hurdle and
41 of
160 are robust; the robust accounts run a median
$134,903 of peak capital at a median
18.4% annualized (largest:
$3.30M). The two-sided / market-maker accounts that
the screen removed lost money on their favorite inventory
(pooled ROI -0.50% on
$590.71M). Wallet-level archetypes:
193 of the screen-passing sample
wallets are pre-resolution harvesters, 2 mixed and only
2 put most of their favorite cost
in after the outcome — the settlement-delay trade is a side activity of harvesters, not a population of specialists.

### 4.2 The two archetypes, position level (screen-passing sample cohort)

`PRE` = first entry strictly before the decision clock (event finished; else sports game start + 3h; else scheduled
`endDate`); `POST` = at or after it.

| Positions | n | Wallets | Cost | Avg entry | Hit | Realised ROI | Lock d | pre-end d | settle-lag d | Yield on locked USDC | Losses |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Pre-resolution, all** | 230,133 | 197 | $943.42M | 0.970 | 98.1% | +0.98% | 33.8 | 30.7 | 3.0 | +10.6% | 6,875 |
| Pre, 85–90¢ | 20,008 | 196 | $52.92M | 0.877 | 90.7% | +3.65% | 49.5 | 44.7 | 4.8 | +26.9% | 2,321 |
| Pre, 90–95¢ | 35,877 | 197 | $131.52M | 0.929 | 95.5% | +2.49% | 42.4 | 39.0 | 3.4 | +21.5% | 2,340 |
| Pre, 95–98¢ | 46,139 | 197 | $201.76M | 0.967 | 98.3% | +1.42% | 34.6 | 31.8 | 2.8 | +14.9% | 1,305 |
| Pre, 98–99.8¢ | 128,109 | 196 | $557.22M | 0.991 | 99.5% | +0.22% | 29.9 | 27.0 | 2.9 | +2.7% | 909 |
| **Post-outcome, all** | 21,959 | 191 | $122.01M | 0.985 | 98.9% | +0.24% | 3.4 | 0.0 | 3.4 | +25.7% | 442 |
| Post, 85–90¢ | 1,012 | 148 | $2.89M | 0.874 | 81.2% | -6.51% | 5.1 | 0.0 | 5.1 | -465.4% | 139 |
| Post, 90–95¢ | 1,975 | 170 | $5.70M | 0.930 | 95.3% | +1.59% | 8.5 | 0.0 | 8.5 | +67.9% | 126 |
| Post, 95–98¢ | 3,131 | 172 | $12.64M | 0.969 | 97.9% | +0.88% | 5.0 | 0.0 | 5.0 | +63.9% | 105 |
| Post, 98–99.8¢ | 15,841 | 186 | $100.78M | 0.994 | 99.8% | +0.28% | 2.9 | 0.0 | 2.9 | +35.1% | 72 |
| Pre, held to resolution | 220,710 | 197 | $930.84M | 0.970 | 98.2% | +1.08% | 33.8 | 30.7 | 3.1 | +11.6% | 5,869 |
| Pre, sold early at ≥ 85¢ (cash-out) | 7,803 | 182 | $10.32M | 0.951 | 96.1% | +1.36% | 35.9 | 35.7 | 0.1 | +13.8% | 415 |
| Pre, sold early below 85¢ (stop-out) | 1,620 | 157 | $2.26M | 0.934 | 59.4% | -39.49% | 7.2 | 7.1 | 0.1 | -2010.4% | 591 |
| Post, held to resolution | 21,399 | 191 | $120.78M | 0.985 | 99.0% | +0.36% | 3.5 | 0.0 | 3.4 | +38.2% | 355 |
| Post, sold early below 85¢ (stop-out) | 153 | 68 | $0.30M | 0.948 | 61.6% | -53.08% | 2.5 | 0.0 | 2.5 | -7791.0% | 67 |

1. **Pre-resolution harvesting** is where the dollars are: realised ROI
   +0.98% over
   33.8 lock days →
   10.6% annualized on locked capital. ROI falls monotonically with entry
   price; at 98–99.8¢ — where most of the money sits — the yield is
   2.7%, below the risk-free rate.
2. **Post-outcome settlement-delay arbitrage** is a real, separate carry: almost all of its lock *is* settlement lag
   (3.4 of
   3.4 days), ROI per trade is tiny
   (+0.24%) and the annualized yield
   (25.7%) is carried by short lags. It is not safe: it took
   442 total losses on "decided" outcomes, and buying post-outcome at 85–90¢ lost
   -6.51% — a market still at 87¢ after its deadline is disputed or
   undecided, not cheap. This matches the autopsy (§2): post-deadline losses are resolution surprises.
3. **Stop-outs are expensive.** Favorite positions sold below 85¢ realised
   -39.5% (pre) and
   -53.1% (post) on small volume; the bulk of capital is held
   to resolution. Early sales at ≥ 85¢ are settlement cash-outs and are kept separate from stop-outs.

Ranked registry (annualized return on exit-adjusted peak concurrent capital, event breadth, quarterly consistency,
drawdown / peak capital, screens, cohort): `tables/wallet_registry.csv`; structural-operation counts:
`tables/wallet_structural.csv`.
