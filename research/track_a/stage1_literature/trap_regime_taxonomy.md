# Track A Stage 1 -- Trap / Regime Taxonomy

Negative-EV traps are labelled **T**, candidate positive-EV regimes **P**. Bracketed ids are rows of `literature_matrix.csv`; `parlay_math §n` refers to sections of `parlay_math.md` (script-verified numbers).

**Evidence grade:** **S** = strong (several independent studies, or direct Polymarket evidence plus official documentation); **M** = moderate (one direct study, or several working papers / close analogues); **W** = weak (analogy, theory, or documentation only; untested on Polymarket favorites).

"Sign" is the expected effect on a buyer of the heavy favorite (A1) or of the synthetic/native parlay (A2).

---

## A. Favorite-buying (Sub-track A1)

### Traps

| id | Trap | Mechanism | Supporting sources | Grade |
|---|---|---|---|---|
| **T1** | Steamroller / peso tail | Harvesting a small premium means rare total losses. Short samples with no disaster overstate the edge. Funding and margin constraints force exits at the worst time. The 90c+ hit rate in a quiet sample is not the population rate. | [brunnermeier_nagel_pedersen_2008] [barro_2006] [krasker_1980] [broadie_chernov_johannes_2009] [santa_clara_saretto_2009] [mitchell_pulvino_2001] [ilmanen_2012] [jurek_stafford_2015] | S (finance analogues); untested on PM |
| **T2** | Late-horizon favorite *over*pricing in fast or noisy domains | In some domains favorites become overpriced close to resolution. Polymarket weather favorites at 70-90c in the last 1-12h are the main case. In-play soccer underestimates late longshot goals. Short-horizon weather has a calibration slope of 0.69 (prices too extreme). | [qiu_2026_weather_flb] [angelini_deangelis_singleton_2022] [le_2026_crowd_wisdom] | M |
| **T3** | Reverse FLB in two-outcome sports lines | In binary moneyline markets the public leans to favorites, so favorites can be overbet. Direction depends on the number of outcomes. | [woodland_2003_mlb_reverse] [newall_cortis_2021_review] [dmochowski_2026_profit_bias] | M |
| **T4** | Oracle / wording tail | Subjective wording, late clarifications, premature proposals and concentrated UMA voting can resolve a "certain" favorite to 0. Documented cases: the Zelensky "suit" market (~$210M), the Strategy BTC sale (~$50M, now in litigation) and the Ukraine minerals market (~$7M). About 1.0% of proposals are disputed. Disputed events carried $972M of volume. Free-riding disputers allow wrong outcomes to finalize. | [wired_2025_zelensky_suit] [decrypt_2026_strategy_lawsuit] [liu_2026_oracle_not_enough] [wen_zhou_huang_2026_uma_llm] [nechepurenko_2026_resolution_1] [ma_bao_wen_2026_optimistic] [uma_docs_dvm2] [polymarket_docs_resolution] [gebele_matthes_2026_semantic] | S (existence); rate per price band unknown |
| **T5** | Time-value illusion / capital lock-up | A 95c claim far from expiry is a *delayed* dollar. Most of the raw "edge" is a settlement discount: discount adjustment removes 48-88% of the horizon gradient. Benchmarks: T-bills 3.7-4.0% and DeFi USDC about 3.7%. Disputes add 4-6 days. Some modern oracle routes take a median 2-8.6 days from request to first proposal. | [gebele_matthes_2026_lockup] [page_clemen_2013_calibration] [maresca_2026_interest] [nechepurenko_2026_resolution_1] [polymarket_docs_resolution] [ust_fiscaldata_bill_rates] [defillama_usdc_lending]; parlay_math §7 | S |
| **T6** | Fee / spread / tick drag on takers | The taker fee per dollar is feeRate x (1-q): 0.25% at q=0.95 with a 0.05 rate, comparable to the whole measured favorite edge of +0.28% to +0.83%. A one-cent half-tick at 95c costs 0.53% per dollar. Taker rebates are weighted by (1-p), so favorite takers earn almost nothing back. | [polymarket_docs_fees] [polymarket_docs_taker_rebates] [polymarket_tick_size_rule] [dubach_2026_orderbook] [cardozo_rivero_2026_polymarket_flb] [burgi_deng_whelan_2025_kalshi] [kalshi_fee_schedule]; parlay_math §6 | S |
| **T7** | Correlated-slate cluster crash | Favorites on the same night, slate or week share common factors. Positive dependence fattens P(>=2 losses): for p=0.95, k=10 it rises from 0.086 to 0.117 at latent rho 0.3. Carry and merger-arbitrage returns load on crashes. | [brunnermeier_nagel_pedersen_2008] [mitchell_pulvino_2001]; parlay_math §8.1 | M (analogue + simulation) |
| **T8** | "By date X" timing trap | A high price means "likely", not "imminent". Prices one day ahead predicted only 56% of unscheduled geopolitical events. 74% of Yes/No markets resolve No. Deadline markets carry timing and wording risk on both sides. | [fan_2026_whether_when] [decrypt_2026_strategy_lawsuit] | M |
| **T9** | Mechanical-settlement manipulation | Short crypto contracts that settle on a movable spot price can be pushed at settlement. This was observed on the 5-minute BTC contract and removed by 60-second averaging. | [dai_jia_yu_2026_settlement_manip] | M |
| **T10** | Structural payout traps | In augmented NegRisk the placeholder "Other" outcome can change definition. A 50-50 "Unknown" resolution pays 0.5: 410 of 99,283 resolved conditions (~0.4%). The docs advise trading only named outcomes. | [polymarket_docs_negrisk] [nechepurenko_2026_resolution_2] [polymarket_docs_resolution] | M |
| **T11** | Phantom-edge overbetting | Some venues have well-calibrated favorites: Kalshi CPI and unemployment favorites show bias -0.03 and -0.028 (n.s.). Kelly sizing on an over-estimated edge turns growth negative (parlay_math §9: g = -0.0011 per bet at full Kelly). | [krause_2026_cpi] [krause_2026_unemployment] [baker_mchale_2013] [uhrin_sir_hubacek_2021] [thorp_2006_kelly] | M |
| **T12** | Capacity / concentration | Carry profits are thin and concentrated. The top-10 settlement-liquidity providers made about $6k-$24k each. The top 1% of winners capture 76.5% of profits. The edge may not scale to target capital. | [gebele_matthes_2026_lockup] [akey_2026_who_wins] | M |

### Candidate positive-EV regimes

| id | Regime | Mechanism | Supporting sources | Grade |
|---|---|---|---|---|
| **P1** | Maker-side favorite buying in FLB-positive categories | Measured edges: favorites at >=90c earn +0.28% to +0.83% on Polymarket; Kalshi is positive above 70c. Makers beat takers everywhere, pay no fee and receive rebates. This matches Cycle 1's +1.0% maker / +0.7% taker result. | [cardozo_rivero_2026_polymarket_flb] [burgi_deng_whelan_2025_kalshi] [becker_2026_wealth_transfer] [akey_2026_who_wins] [polymarket_docs_maker_rebates] [polymarket_docs_fees] [zitzewitz_2026_political_bias] [abinzano_2015_tennis_exchange] [cain_law_peel_2000] | S (sign) / M (size) |
| **P2** | Low-fee or fee-free categories | Geopolitics has a 0 fee rate. Economics, weather, culture, mentions and non-election politics are at 0.01 (0.05% per dollar at q=0.95). The cost hurdle is 5x lower than in 0.05 categories, but category-specific traps apply (T2 in weather, T4 in geopolitics). | [polymarket_docs_fees] | W (documentation only) |
| **P3** | Post-event settlement-liquidity carry ("bonding") | The outcome is already known but redemption is pending. Buying 0.995-0.999 and holding through UMA settlement earned a median APY of 6.22% (mean 29.08%) for the top bonding traders. It has a near-zero outcome risk but residual oracle risk (T4), and capacity is tiny (T12). | [gebele_matthes_2026_lockup] [nechepurenko_2026_resolution_1] [nechepurenko_2026_resolution_2] [uma_docs_prediction_markets] | M |
| **P4** | Late-game favorite underpricing ("Yogi Berra") | In some in-play markets traders overweight a losing side's comeback in the final moments. In the last 10 minutes, sports contracts at 10-40c almost never win. This conflicts with T2, so the sign must be tested by domain. | [page_2011_yogi_berra] [moshrefi_2026_parlays] | M/W |
| **P5** | Long-horizon political / multi-outcome favorites (with holding rewards) | The FLB is strongest in political markets (logit slope 1.3-1.6 and >1 across venues). On eligible events the 3.25% holding reward offsets part of the time-value cost. The edge must be measured *net of the settlement wedge* (T5). | [zitzewitz_2026_political_bias] [le_2026_crowd_wisdom] [page_clemen_2013_calibration] [zitzewitz_2026_predictit_limits] [polymarket_holding_rewards] [gebele_matthes_2026_lockup] | M |
| **P6** | NegRisk-compressed or logically mispriced baskets | NegRisk conversion compresses the settlement wedge. Logical-constraint violations exist across related contracts: YES+NO<1, and prices outside the convex hull earning up to 3.5%/week as an ideal upper bound. Cross-venue deviations are 2-4%. | [gebele_matthes_2026_lockup] [saguillo_2025_arbitrage] [shi_zhai_2026_combinatorial_arb] [gebele_matthes_2026_semantic] | M |
| **P7** | Insurance-premium analogue | Selling tail insurance has historically earned a premium: straddles lose ~3%/week for buyers, puts are overpriced, and the option FLB mirrors racing. This supports the sign of a favorite premium but not its size net of crashes (T1). | [coval_shumway_2001] [bondarenko_2014] [hodges_tompkins_ziemba_2003] [carr_wu_2009] [ilmanen_2012] [hausch_ziemba_rubinstein_1981] [metsola_2012] [hegarty_whelan_2025] | M (analogue) |

---

## B. Parlay construction (Sub-track A2)

### Traps

| id | Trap | Mechanism | Supporting sources | Grade |
|---|---|---|---|---|
| **T13** | Compounded vig on native or bookmaker parlays | Bookmaker margins compound across legs. Complex bets carry the highest expected losses, and request-a-bet margins are 43.7% (74.6% at long odds). Cross-game prediction-market parlays are overpriced relative to the product of their legs. Polymarket Combos pay the 0.05 taker rate on the combo price, earn no maker rebate, and fill via RFQ with optional quoter last look. | [cortis_2015_accumulators] [newall_2015_bookies] [newall_2021_request_a_bet] [moshrefi_2026_parlays] [borghesi_2026_parlay_margins] [polymarket_docs_combos] [polymarket_docs_fees]; parlay_math §6.1 | S |
| **T14** | Over-chaining / ruin | An all-in ladder has ruin probability 1-p^k and E[log W] = -inf. A 10x ladder from 95c legs needs 45 legs and loses 84-88% of the time even with a 0.5-1% per-leg edge. | [thorp_2006_kelly] [maclean_thorp_ziemba_2010] [samuelson_1971_fallacy] [ethier_2004_median] [maclean_ziemba_blazenko_1992]; parlay_math §4-§5, §10 | S (math) |
| **T15** | Edge illusion | Ladder expectancy is ((1+e)/(1+c))^k - 1. Chaining cannot turn a zero-edge or cost-dominated leg into a positive-EV ticket. At fair multiplicative pricing, parlays add nothing to Kelly growth: terminal wealth factorizes across legs. | [grant_johnstone_kwon_2008] [long_2026_parlay_kelly] [whitrow_2007]; parlay_math §2-§3, §6 | S (theory) |
| **T16** | Hidden dependence / payout-structure traps in combos | Negatively dependent or mutually exclusive legs (e.g. legs from the same NegRisk event) can make the joint impossible or overpriced. A leg resolving 50-50 stays in the combo and halves the payout. Positive dependence that helps the combo buyer also raises A1 cluster risk (T7). | [polymarket_docs_combos] [polymarket_docs_negrisk] [whelan_2024_mutually_exclusive]; parlay_math §8 | M |

### Candidate positive-EV regimes

| id | Regime | Mechanism | Supporting sources | Grade |
|---|---|---|---|---|
| **P8** | Zero-vig sequential ladder on maker-filled +EV legs (ring-fenced lottery) | Costs only apply leg by leg. If P1 legs exist with net edge e > c, the ladder's EV is the compounded net edge: for example +28.2% at k=25, e=1%, c=0 and +13.2% at c=0.5%. This is payoff shaping, not added edge, and it is growth-dominated by fractional Kelly. | [grant_johnstone_kwon_2008] [long_2026_parlay_kelly] [ross_1974_gambling]; parlay_math §4-§6 | W (conditional on P1) |
| **P9** | Positively correlated combos priced near the product of marginals | When a quoter prices the joint as independent, positive dependence is an edge for the buyer: +1.6% for two p=0.95 legs at rho=0.3, and +15.7% for 10 legs at latent rho 0.3 (MC). Evidence includes same-game spread/total correlation in college football. Independent parlay books on Kalshi NBA lost $174k on replay where LOPMM did not. Sophisticated RFQ quoters will price this. | [davis_dawson_krieger_2018] [moshrefi_2026_lopmm] [rana_2026_parlaymarket] [hanson_2007_lmsr] [kalshi_docs_multivariate]; parlay_math §8 | W/M |
| **P10** | Logical-relation combos / arbitrage | Use combos or baskets whose leg prices violate logical constraints (implication, exclusivity, convex hull). These are near risk-free but capacity and execution limited. | [shi_zhai_2026_combinatorial_arb] [saguillo_2025_arbitrage] [gebele_matthes_2026_semantic] | M |

---

## Implications for Stage 2 filters (from the traps)

- **T4/T10:** flag markets that have bulletin-board clarifications, subjective terms (wear, say, confirm, announce, "credible reporting"), an augmented-NegRisk placeholder or "Other" outcome, or a prior dispute history. Compare loss rates of flagged vs unflagged markets at the same price band.
- **T5:** always report annualized yield on **actual lock days** (entry to redemption). Split pre-`endDate` time from post-`endDate` settlement lag.
- **T6:** stratify maker vs taker and fee category, and compute net-of-fee returns with `feeRate x (1-p)`.
- **T7:** cluster bootstrap by `canonical_event x settlement_week` (Anti-regression Rule 9). Measure same-day co-loss frequency.
