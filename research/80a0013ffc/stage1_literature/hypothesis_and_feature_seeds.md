# Stage 1: Hypothesis & Feature Seed List (Bridge to Stage 2)

> **Purpose:** Translate Stage 1 theoretical mechanisms and empirical findings into concrete, testable hypotheses and measurable wallet/trade features to guide Stage 2 Polymarket empirical analysis and reverse-engineering.

---

## 1. Testable Empirical Hypotheses for Stage 2

### H1 — The `NO`-Side Asymmetry Hypothesis (Derived from Becker 2025/2026 [secondary practitioner]; Qiu & Qiu 2026)
- **Statement:** Among profitable Polymarket long-shot accounts, a disproportionate share of positive expectancy comes from buying **cheap `NO`** ($p_{\text{NO}} \le 0.25$, equivalent to fading overpriced $75¢$–$99¢$ `YES` favorites) compared to buying cheap `YES` ($p_{\text{YES}} \le 0.25$).
- **Stage 2 Test:** Split all classified long-shot positions by `outcome_side` (`YES` vs `NO` where entry price $\le 0.25$). Compare realized ROI, hit-rate vs. implied-price excess, and mark-to-market CLV across sides, both market-wide and among top prioritized accounts.

### H2 — Category-Conditional FLB Inversion Hypothesis (Derived from Cardozo & Rivero-Wildemauwe 2026; Le 2026)
- **Statement:** Aggregate long-shot expectancy on Polymarket is strongly negative in retail-crowded **Crypto** and **Headline Politics** `YES` tails, but neutral-to-positive in **Sports**, **Weather / Objective Quantitative Niches**, and **Event-Grouped Multi-Outcome** structures.
- **Stage 2 Test:** Measure empirical calibration (realized win rate minus implied entry price, and ROI per dollar risked) across Polymarket categories/tags and binary vs. NegRisk structures, using both contract-level and parent-event-level aggregation.

### H3 — Convexity Harvesting vs. Hold-to-Expiry Hypothesis (Derived from Bondarenko 2014; Constantinides, Jackwerth & Savov 2013)
- **Statement:** Accounts that actively harvest intermediate probability expansion (**Convexity Swing** at `exit_vwap < 0.85` or **Partial Scale-Out / Free-Roll** exits) achieve materially higher consistency, faster capital turnover, and higher positive-expectancy survival rates than pure hold-to-resolution long-shot bettors.
- **Stage 2 Test:** On resolved markets only (evaluated symmetrically), classify every long-shot position into `HOLD_TO_RESOLUTION` (`sell_ratio < 0.15`), `SETTLEMENT_CASHOUT` (`sell_ratio >= 0.80` and `exit_vwap >= 0.85`, economically equivalent to a winning hold), `CONVEXITY_SWING` (`sell_ratio >= 0.80` and `exit_vwap < 0.85`), or `PARTIAL_FREE_ROLL` (`0.15 <= sell_ratio < 0.80`). Compare account-level expectancy, hit rate, and capital lockup duration across exit modes without conflating pre-settlement cash-outs with true intermediate swings.

### H4 — Time-to-Expiry Regime Split Hypothesis (Derived from Page & Clemen 2013; Qiu & Qiu 2026)
- **Statement:** Long-shot profitability bifurcates by time-to-expiry:
  - *Distant-horizon* ($>30$ days) cheap `YES` contracts suffer from capital-lockup overpricing (negative EV if held, viable only for catalyst swing).
  - *Imminent / late-stage* ($<24$–$72$ hours) cheap `NO` (fading overconfident favorites) and catalyst-adjacent entries ($1$–$14$ days before known catalysts) exhibit localized positive EV.
- **Stage 2 Test:** Bucket entries by `hours_to_resolution` (`<24h`, `1-7d`, `7-30d`, `>30d`) interacted with `YES`/`NO` side and exit mode.

### H5 — Parent-Event Basket & Multi-Outcome Tail Selection Hypothesis (Derived from Cardozo & Rivero-Wildemauwe 2026; Gebele et al. 2026)
- **Statement:** Sophisticated long-shot accounts in NegRisk multi-outcome events do not spray blindly across all $1¢$ bins; instead, they selectively target 1–3 mispriced contenders in the $5¢$–$20¢$ band (or fade an overpriced dominant favorite via cheap `NO`) without engaging in full-set conversion arbitrage.
- **Stage 2 Test:** After strictly excluding accounts with high `SPLIT`/`MERGE`/`CONVERSION` ratios or full-set coverage, analyze `outcomes_bet_per_event` and entry-price distributions inside NegRisk parent events.

### H6 — Closing Line Value (CLV) / Mark-to-Market Persistence Hypothesis (Derived from Kaunitz, Zhong & Kreiner 2017 & Section 2)
- **Statement:** Because binary long-shot outcomes are extremely noisy, genuine skill separates from lucky 1–3 hit survivorship via **intermediate mark-to-market edge**: skilled long-shot accounts show positive price appreciation (max favorable excursion and/or positive CLV relative to subsequent market mid-prices) *even on positions that ultimately resolve to $0$*.
- **Stage 2 Test:** For every candidate account's long-shot entries, compute mark-to-market price trajectory (e.g., max subsequent price, price 24h/7d post-entry, or final pre-resolution price) to distinguish lucky lottery winners from repeatable edge operators.

### H7 — Sizing Geometry & Risk-Cap Discipline Hypothesis (Derived from Baker & McHale 2013; MacLean et al. 2011)
- **Statement:** Sustainable, large-scale long-shot accounts do not bet uniform percentages of bankroll indiscriminately; they exhibit structured sizing geometry—either **constant dollar risk**, **bounded fractional Kelly** (scaling stake modestly with perceived edge/price band), or **laddered DCA** across price drops—while capping single-event loss exposure.
- **Stage 2 Test:** Regress `log(stake_usd)` on `log(entry_price)` per account to classify sizing geometry (`constant_risk` slope $\approx 0$, `constant_payout` slope $\approx +1$, `convex_scaling` slope $< 0$), and measure max single-event loss vs. total deployed capital.

### H8 — Execution Friction & Order-Entry Footprint Hypothesis (Derived from Dubach 2026; Bürgi, Deng & Whelan 2026)
- **Statement:** Because Polymarket has a documented long-shot spread premium, top positive-expectancy long-shot accounts either accumulate passively via resting maker limit orders (`taker_only=false` minus `taker_only=true`) across multi-hour laddered spans rather than crossing wide spreads in instantaneous taker sweeps.
- **Stage 2 Test:** Measure direct maker vs. taker share via Data API `/v2/trades?user=...&taker_only=true`, `entry_span_hours` (`last_buy_ts - first_buy_ts`, distinguishing instantaneous `0.0h` sweeps from multi-hour laddering), and `fills_per_position` across both winners and negative-EV controls.

---

## 2. Feature Seed List for Stage 2 Data Pipeline

### A. Trade & Position-Level Features (Tier 1)
1. `entry_vwap`: Volume-weighted average entry price of the long-shot leg (`0.005 <= p <= 0.25`).
2. `price_band`: `ULTRA` (`0.005–0.05`), `CORE` (`0.05–0.15`), `NEAR` (`0.15–0.25`).
3. `outcome_side`: `YES` vs `NO` (normalized to the purchased token's implied probability).
4. `is_negrisk` & `event_id`: Whether market belongs to a multi-outcome NegRisk parent event.
5. `exit_mode`: `HOLD_TO_RESOLUTION` (`sell_ratio < 0.15`), `SETTLEMENT_CASHOUT` (`sell_ratio >= 0.80` and `exit_vwap >= 0.85`), `CONVEXITY_SWING` (`sell_ratio >= 0.80` and `exit_vwap < 0.85`), `PARTIAL_FREE_ROLL` (`0.15 <= sell_ratio < 0.80`) — evaluated strictly on resolved markets (`settled_price is not None`), with unresolved positions tracked separately.
6. `stake_usd`, `realized_pnl_usd`, `roi`: Realized return on deployed capital.
7. `implied_ev_excess`: `realized_outcome - entry_vwap` (for hold-to-resolution) or `(exit_vwap - entry_vwap) / entry_vwap` (for swings).
8. `ex_ante_hours_to_end`: `scheduled_endDate_ts - first_entry_ts` (using ex-ante scheduled `endDate`, never realized `closedTime`, with date-only midnight-UTC fallbacks flagged separately).
9. `mfe_ratio`: Max Favorable Excursion (`max_post_entry_price / entry_vwap`) — critical CLV/mark-to-market signal on losing bets, reported alongside exact price-history coverage (`clv_n`).

### B. Exclusion-Filter Signals (Tier 1 & Tier 2 Hygiene)
1. `two_sided_market_ratio`: Fraction of markets where account buys *both* `YES` and `NO` within the same market (flags market makers & paired-leg hedgers; position-level hedge exclusion triggers if `other_usdc >= 0.15 * buy_usdc` OR `other_usdc >= $5,000`).
2. `split_merge_convert_ratio`: Count & USD volume of `SPLIT`, `MERGE`, and `CONVERSION` on-chain/Data-API activity relative to `TRADE` volume (flags NegRisk bundle arbs & mint/burn market makers).
3. `negrisk_multi_leg_coverage`: Fraction of sibling outcomes simultaneously held in a NegRisk parent event (flags full-set arb vs. selective 1–3 contender bets).
4. `symmetric_late_end_filter`: Exclude entries with exact ex-ante `endDate` occurring `< 1.0 hour` before or after scheduled `endDate` **symmetrically for both winners and losers** (never conditioned on `settled_price == 1.0`).
5. `dust_filter`: Exclude positions with `stake_usd < $10`.

### C. Account-Level Prioritization & Fingerprinting Features (Tier 2)
1. **Scale Axis:** `ls_total_staked_usd`, `ls_realized_pnl_usd`, `ls_max_concurrent_exposure_usd`, `ls_median_position_usd`.
2. **Expectancy Axis:** `ls_roi` (`realized_pnl / total_staked`), `payoff_weighted_edge` (`sum(payout) / sum(implied_expected_payout) - 1`), `bootstrap_roi_ci_low` (5th percentile over event-clustered bootstrap), `z_score_vs_implied_null`, `losing_bet_mfe_median` (mark-to-market skill on losers).
3. **Breadth & Focus:** `ls_unique_events` (minimum threshold $\ge 8$–$10$ independent parent events), `ls_share_of_total_staked`, `ls_share_of_total_pnl`.
4. **Behavioral Fingerprints:** `no_side_share`, `swing_exit_share`, `category_entropy` & `top_category`, `negrisk_share`, `median_fills_per_pos`, `sizing_price_elasticity` ($\beta$ of $\log(\text{stake})$ on $\log(p)$), `median_hold_hours`.
