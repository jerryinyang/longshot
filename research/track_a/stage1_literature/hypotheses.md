# Track A Stage 1 -- Testable Stage 2 Hypotheses

Every hypothesis can be confirmed or refuted with two Polymarket data sources:

- **Trade tape:** fills with price, size, maker/taker flag and timestamps; scheduled `endDate`; realized close and redemption time; category; NegRisk flag; outcome.
- **Wallet position histories.**

Metrics follow the Cycle-1 anti-regression rules in plan section 3:

- ex-ante clocks only;
- no outcome-conditioned filters;
- Owen two-way cluster bootstrap on `canonical_event x settlement_week` with >= 2,000 draws;
- both unweighted and stratum-weighted tables;
- lock time ends at the actual exit or `REDEEM`.

Bracketed ids are rows of `literature_matrix.csv`; T/P labels refer to `trap_regime_taxonomy.md`.

**Common definitions**

- Net ROI per $ = (payout - price - fee) / (price + fee), with fee = feeRate x p x (1-p) per share for takers and 0 for makers.
- Annualized yield = (1 + ROI)^(365 / lock_days) - 1, where lock_days runs from entry to redemption or exit.
- Excess yield = annualized yield - r_f, with r_f = 4.0% (T-bill benchmark [ust_fiscaldata_bill_rates]; robustness check at 3.7% DeFi [defillama_usdc_lending]).

---

## Sub-track A1 -- standalone favorites

| id | Hypothesis | Predicted sign | Metric / test | Refuted if | Sources (T/P) |
|---|---|---|---|---|---|
| **H-A1-1** | Favorites are under-priced at the top of the book. Realized win rate minus mean entry price is > 0 in the 90-95c, 95-98c and 98-99.5c bands. It is smaller and not significant at 80-90c. | + (>=90c); ~0 (80-90c) | Per band: hit rate - mean price; net ROI per $; 95% cluster-bootstrap CI | The CI for >=90c includes 0 in both weightings | [cardozo_rivero_2026_polymarket_flb] [burgi_deng_whelan_2025_kalshi] [snowberg_wolfers_2010_flb] (P1) |
| **H-A1-2** | The maker-taker gap is at least the fee. Maker net ROI exceeds taker net ROI by >= feeRate x (1-p) in the same band and category. Taker net ROI is <= 0 for 80-95c in 0.05-fee categories. | maker +, taker <= 0 | Difference in net ROI (maker - taker) by band x fee category; test of taker ROI <= 0 | Taker net ROI > 0 with CI above 0 in 0.05 categories | [polymarket_docs_fees] [akey_2026_who_wins] [becker_2026_wealth_transfer] (T6, P1) |
| **H-A1-3** | Raw ROI is mostly time value. Raw ROI rises with ex-ante `time_to_scheduled_end`, but annualized yield falls. After subtracting r_f x lock_days/365, buckets beyond 30 days show excess ROI near 0. | raw +, excess ~0 for >30d | Raw ROI, annualized yield and excess ROI across buckets (<6h, 6-24h, 1-3d, 3-7d, 7-30d, >30d); slope tests | Excess ROI for >30d stays significantly > 0 | [gebele_matthes_2026_lockup] [page_clemen_2013_calibration] (T5, P5) |
| **H-A1-4** | Favorite returns depend on domain x horizon. Weather favorites (70-95c) in the final 12h have negative ROI. Long-horizon politics favorites are positive. Sports favorites in the final hour are positive. | weather-late -, politics-long +, sports-late + | ROI by category x horizon (stratified); interaction test | The signs match across categories (no heterogeneity) | [qiu_2026_weather_flb] [le_2026_crowd_wisdom] [page_2011_yogi_berra] [moshrefi_2026_parlays] (T2, P4, P5) |
| **H-A1-5** | Settlement lag is a material cost. Lag = redemption-eligible time - `endDate`. Undisputed markets have a median lag < 24h. Disputed markets (~1% of proposals) add >= 3 days. The lag lowers annualized yield of the <3d bucket by more than the 10% hurdle margin. | - | Lag distribution by category, dispute flag and V1/V2 oracle route; annualized yield with and without the lag | Median lag > 24h for undisputed markets, or a negligible yield impact | [nechepurenko_2026_resolution_1] [polymarket_docs_resolution] [uma_docs_prediction_markets] (T5) |
| **H-A1-6** | The left tail is partly filterable ex ante. Among >=90c entries that resolved to 0, flagged markets make up a larger share of losses than of total >=90c notional. Flags: clarification posted, subjective-term lexicon, augmented-NegRisk/"Other", prior dispute, thin book or stale print. | flagged share of losses > flagged share of notional | Ratio (loss share / notional share) with CI; ROI of the unflagged universe vs all | Ratio <= 1 | [wired_2025_zelensky_suit] [decrypt_2026_strategy_lawsuit] [wen_zhou_huang_2026_uma_llm] [liu_2026_oracle_not_enough] (T4, T10) |
| **H-A1-7** | Unscheduled deadline favorites ("No by date X") realize lower ROI than scheduled-event favorites at the same price band. | - | Difference in net ROI (unscheduled deadline - scheduled) within band | No difference, or the reverse | [fan_2026_whether_when] (T8) |
| **H-A1-8** | Upsets cluster. Favorite losses are positively correlated within the same settlement day or event family. P(>=2 upsets in a same-day slate of k favorites) exceeds the independent binomial. | + correlation (risk) | Intra-cluster correlation of loss indicators; observed vs binomial P(>=2 losses); effective-N ratio | ICC ~ 0 and binomial fit not rejected | [brunnermeier_nagel_pedersen_2008] [mitchell_pulvino_2001]; parlay_math §8.1 (T7) |
| **H-A1-9** | Post-event "bonding" carry earns a positive excess yield but has small capacity. Fills at >= 0.995 after the real-world outcome is known and before resolution earn a median annualized yield > r_f with loss rate < 0.1%. Total profit of the top 10 such wallets is < $250k. | + yield, small capacity | Annualized yield distribution; loss count; profit concentration | Median yield <= r_f, or losses > 0.1% | [gebele_matthes_2026_lockup] (P3, T12) |
| **H-A1-10** | Holding rewards compress the discount. Long-dated favorites in reward-eligible events trade closer to par per day-to-resolution than matched non-eligible long-dated markets. | - (smaller raw edge to buyer) | Price-implied discount per year, eligible vs matched controls; difference-in-differences around program start | No difference | [polymarket_holding_rewards] [maresca_2026_interest] [gebele_matthes_2026_lockup] (P5) |
| **H-A1-11** | Fees shift favorite flow to makers. After a category's taker fee was introduced or raised, taker net ROI on favorites fell by about feeRate x (1-p), and the maker share of >=90c fills rose. | - (taker ROI) | Event study around fee-schedule change dates (per-market `feeSchedule`) | No change in taker ROI or maker share | [polymarket_docs_fees] [polymarket_docs_gamma_market_schema] (T6) |
| **H-A1-12** | Bond-harvester wallets have positive but fragile returns. Wallets with >= 50% of notional in 85-99.5c pre-`endDate` buys earn a positive annualized return on exit-adjusted peak capital. Their returns are negatively skewed (a single upset erases >= 15 wins), and quarter-to-quarter persistence is modest. | +, negative skew | Wallet-level annualized return on peak capital; skewness; quarterly rank correlation | Return <= 0, or no negative skew | [akey_2026_who_wins] [gebele_matthes_2026_lockup] (P1, T1, T12) |
| **H-A1-13** | Finer ticks above 0.96 lower costs. Above 0.96, markets with a 0.001 tick (vs 0.01) show a smaller effective spread per $ and a higher maker net ROI. | + | Effective spread per $ and ROI by tick regime (tick-size history / `tick_size_change` events) | No difference | [polymarket_tick_size_rule] [dubach_2026_orderbook] (T6) |

## Sub-track A2 -- synthetic and native parlays

| id | Hypothesis | Predicted sign | Metric / test | Refuted if | Sources (T/P) |
|---|---|---|---|---|---|
| **H-A2-1** | Ladders add no edge. Causal, non-overlapping k-leg ladders of 85-98c legs (maker-fillable at entry) have realized expectancy equal to the product of the legs' realized (1 + net ROI) minus 1. The hit rate equals the product of realized leg hit rates. Ladder EV is never greater than compounded leg EV. | = (equivalence) | Realized ladder EV vs compounded leg EV across bootstrap ladders; k in {5, 10, 25, 45} | Ladder EV significantly exceeds compounded leg EV (would indicate selection/lookahead bugs) | [grant_johnstone_kwon_2008] [long_2026_parlay_kelly]; parlay_math §2-§3 (T15) |
| **H-A2-2** | Fractional Kelly beats the ladder on the same legs. Over the same historical leg sequences, half-Kelly sequential betting has a higher median terminal multiple and lower probability of losing >= 90% than the all-in ladder. | Kelly > ladder (median); ladder > Kelly only in P(reach >= 10x within k legs) | Median terminal multiple, P(DD90), P(reach target) on replayed sequences | Ladder has a higher median and lower ruin | [maclean_thorp_ziemba_2010] [thorp_2006_kelly] [ethier_2004_median]; parlay_math §9-§10 (T14) |
| **H-A2-3** | Native Combos carry vig. Polymarket Combo fills are priced above the product of contemporaneous leg mids. Implied margin = combo price / product(q_mid) - 1 > 0 and increases with leg count. Combo buyers' realized net ROI < 0. | - for combo buyers | Margin by leg count from combo activity (combo RFQ/activity feeds) matched to leg CLOB mids at fill time; realized ROI of combo YES buys | Margin <= 0, or realized ROI >= 0 | [moshrefi_2026_parlays] [newall_2021_request_a_bet] [cortis_2015_accumulators] [polymarket_docs_combos] (T13) |
| **H-A2-4** | Simultaneously open favorites are correlated within families. The pairwise outcome correlation between >= 85c favorites is > 0 within the same event, same-day sports slate or same-week crypto target, and ~0 across unrelated categories. | + within, 0 across | Indicator (phi) correlation and joint-win frequency vs product of marginals, by pair type | No within-family dependence | [davis_dawson_krieger_2018]; parlay_math §8 (T7, P9) |
| **H-A2-5** | Correlation edge does not survive combo pricing. For combos whose legs are positively dependent (same game or event), realized joint frequency exceeds the product of leg prices but not the combo price. Net buyer ROI is <= 0 except where quoted near the product of marginals. | <= 0 net | Realized joint win rate vs product(q) vs combo price; ROI by dependence class | Positive net ROI with CI > 0 for dependent-leg combos | [moshrefi_2026_lopmm] [rana_2026_parlaymarket] [davis_dawson_krieger_2018] (P9, T13) |
| **H-A2-6** | Ladders are slow in calendar time. The calendar time to complete a k-leg ladder (counting only qualifying legs with net edge > cost, sequentially non-overlapping, including settlement lag) is long enough that a 10x ladder at 95c (45 legs) exceeds 90 days for a single ring-fenced stake. | - (slow) | Distribution of days to complete k legs from historical qualifying-leg availability | Median completion < 30 days | parlay_math §5, §7 [nechepurenko_2026_resolution_1] (T5, T14) |
| **H-A2-7** | Combo traders lose. Wallets that buy combo YES positions have negative realized ROI on combos, and their combo ROI is below their own single-leg ROI. | - | Wallet-level paired comparison of combo vs singles ROI | Combo ROI >= singles ROI | [newall_2015_bookies] [moshrefi_2026_parlays] (T13) |
| **H-A2-8** | Logical-constraint violations persist across related contracts (implication, exclusivity, NegRisk sums). They are executable at displayed depth for a net-of-fee return > 0, with short half-life and small capacity. | + small | Count, duration and executable PnL of violations replayed against recorded books (research-server recorder) | No executable violations after fees | [shi_zhai_2026_combinatorial_arb] [saguillo_2025_arbitrage] (P10) |

---

### Data notes

- **H-A2-3/5/7 need combo fills.** Polymarket documents a combo-markets endpoint and combo activity/RFQ feeds (see [polymarket_docs_combos]). Whether historical combo fills are retrievable at scale must be checked in Stage 2 before committing to these tests.
- **H-A1-10/11 use per-market fields.** They rely on `holdingRewardsEnabled` (seen in live Gamma objects but not documented in the official docs fetched) and `feeSchedule` (documented schema: `{exponent, rate, takerOnly, rebateRate}`). Field semantics must be validated empirically: for example, check that `rate` x p x (1-p) reproduces charged fees on known fills.
