# Pillars A and B: Favorite-longshot bias and prediction-market microstructure. Synthesis notes

Scope: 70 sources in `pillar_AB_matrix.jsonl`. Ids in square brackets refer to that file. "Fulltext" means the PDF was read; for many 2025-2026 SSRN papers only abstracts or secondary summaries could be retrieved, because SSRN blocks automated access. Each claim below is tagged accordingly.

---

## (i) Longshot returns by price band and venue type

**Racetrack (pari-mutuel, high take-out).** Across 6.4M US horse starts (1992-2001), win bets at 100/1 or longer return about **-61%**, random betting about **-23%**, and always backing the favorite about **-5.5%** [snowberg_wolfers_2010_flb, fulltext]. Compound-bet pricing favours probability misperception over risk-love. FLB is near-universal at tracks; the few exceptions (e.g. [busche_hall_1988_exception], metadata only) are deep, sophisticated pools.

**Bookmakers vs exchanges.** The bias is larger with bookmakers, where margins are loaded onto longshots and adverse selection applies [shin_1991_optimal_odds, vaughan_williams_paton_1997_british, whelan_2023_risk_aversion_flb]. It is smaller but still present on person-to-person exchanges [smith_paton_vw_2006_exchange, abinzano_2015_tennis_exchange]. On a tennis exchange it scales with volume, uncertainty and attention, and falls with institutional presence [abinzano_2017_trading_activity].

**Older prediction markets.** On Intrade (2002-07; 1,787 markets, 512,612 trades) the longshot bias rises with time to expiry and is close to zero near expiry. Out-of-sample "buy above 0.50 / sell below 0.50" earned 5.3-9.6% undiscounted, wiped out at a 15-25% discount rate [page_clemen_2013_calibration, fulltext]. PredictIt, with an $850 cap and a 10% profit fee, overpriced longshots more than other markets, and bid sums persistently exceeded 110 [zitzewitz_2026_predictit_limits, fulltext]. Most political markets from 1880 to 2025 show an FLB (logit slope above 1) [zitzewitz_2026_political_bias]. IEM reportedly shows none [berg_rietz_2018_iem_longshots, metadata]. Manifold and Metaculus forecasts, with no money at stake, also show an FLB [zubchenko_chernov_2026_forecasting_platforms].

**Kalshi (CLOB, 2021-Apr 2025, 313,972 contract prices)** [burgi_deng_whelan_2025_kalshi, fulltext]:
- Contracts at **10c or less lose over 60%** after fees. Losses shrink as price rises. Contracts above 50c earn small positive returns, significant above 70c. The mean pre-fee return across contracts is about -20%.
- **Takers average -31.5% and makers -9.6%.** Both show the FLB pattern, and makers who buy at 50c or more earn +2.6%.
- 1-10c contracts are 33.8% of all observations. The bias holds in every volume quintile, every trade-size quintile, every category and every year, though it is weaker in 2025.
- Practitioner tier, 72.1M Kalshi trades [becker_2026_wealth_transfer]: at 1c, takers win 0.43% of the time against 1% implied, while makers win 1.57%. 5c contracts win 4.18%. **At 1c, YES has an EV of -41% while NO has +23%.**

**Polymarket (588M trades, 2.48M wallets, Nov 2022-Mar 2026)** [cardozo_rivero_2026_polymarket_flb, fulltext]:
- Purchases below 10c return **-6.3%** weighting child markets equally and **-19.4%** pooling dollars (CI includes 0), but **+4.1%** weighting parent events equally.
- Favorites at 90c or above earn +0.3% to +0.8%.
- In the binned curve, losses are largest around **20-25c**.
- By category (equal child weight): Crypto -14.8%, Politics -16.3%, Weather -25.2%, Culture -26.5%, Tech -20.7%, **Sports +2.4%** (pooled +18.1%, wide CI). Pooled Weather is +24.7%.
- Profits are concentrated in liquidity providers: the top 1% of profitable users take 76.5% of profits [akey_2026_who_wins, abstract]. About 3.5% of accounts, the skilled makers and takers, capture over 30% of gains [gomez_cram_2026_informed_minority, secondary].

**Bottom line for (i).** Buying 1-10c contracts as a taker loses on average in every modern venue studied, by roughly 6-60% depending on venue, weighting and fees. The loss in percentage terms is large because a small probability error is divided by a small price: a 5c contract that wins 3% of the time returns -40% [burgi_deng_whelan_2025_kalshi]. The average hides pockets where the sign flips; see (ii).

---

## (ii) Conditions where longshots were underpriced, or the bias vanished or reversed

1. **Two-outcome, head-to-head sports markets** (favorite above 0.5). There is a reverse FLB in MLB moneylines that persisted across decades [woodland_2003_mlb_reverse]. NHL showed a reverse FLB strong enough to be profitable before it decayed [woodland_2010_nhl_reverse]. A review finds binary sports markets often show favorite bias and multi-outcome markets longshot bias [newall_cortis_2021_review]. NFL against-the-spread prediction contracts show a reverse FLB driven by late-season away favourites [borghesi_2012_nfl_reverse]. **Polymarket Sports longshots earn +2.4% (equal child weight) and +18.1% pooled, with no FLB** [cardozo_rivero_2026_polymarket_flb]. Kalshi sports are near-calibrated over most of a contract's life [le_2026_crowd_wisdom, moshrefi_2026_parlays].
2. **Short-horizon weather.** On Kalshi, short-horizon weather prices are overconfident (calibration slope 0.69), so cheap buckets are underpriced [le_2026_crowd_wisdom]. On Polymarket, favorite buckets (70-90%) are heavily overpriced in the final 1-12 hours, which means the cheaper buckets are collectively underpriced [qiu_2026_weather_flb]. Buy-NO on those favorites returned +50.7% post-fee in a one-month test, with a wide CI. Pooled Polymarket weather longshots returned +24.7% [cardozo_rivero_2026_polymarket_flb].
3. **Equal weighting across parent events, or events with few child markets.** Polymarket longshots earn +4.1% when weighted by parent event. The negative average comes from many-child events and from events that attract heavy longshot spending [cardozo_rivero_2026_polymarket_flb]. Likewise, the FLB is worst where the event contains extremely low-probability entrants [greenblatt_cassidy_2026_small_probs].
4. **Passive (limit-order) entry.** On Polymarket, longshot buyers who post offers lose -3.5%, against -31.2% for those who accept asks (equal child weight) [cardozo_rivero_2026_polymarket_flb]. Makers do better than takers at every price on Kalshi [burgi_deng_whelan_2025_kalshi, becker_2026_wealth_transfer]. Winning wallets are liquidity providers [akey_2026_who_wins].
5. **The NO side of extreme contracts.** At 1c on Kalshi, NO has an EV of +23% while YES has -41% [becker_2026_wealth_transfer]. In Polymarket NegRisk events, payoff-bound violations concentrate on the YES side, so YES baskets are rich and the protocol supports NO-side correction [gebele_2026_exec_arbitrage].
6. **Far-dated, high-uncertainty contracts under a martingale view.** If underlying uncertainty is high, binaries should be pulled toward 0.5, so very low far-dated prices may be too low [taleb_2018_martingale]. This is theory and runs against Page-Clemen's empirical finding that long horizons have the worst longshot overpricing [page_clemen_2013_calibration]. Treat it as testable, not established.
7. **Unscheduled geopolitical events.** One day before being reported, prices predicted only 56% of 208 events that did happen, so the cheap "by date X" rungs that later hit were underpriced ex post [fan_2026_whether_when]. But 74% of Polymarket yes/no markets resolve No, so this needs selection.
8. **Informed flow.** In Kalshi Mentions contracts, the longshot bias is large where flow is uninformed and largely corrected where abnormal-size (informed) trading appears. Following that flow at mid-life earned positive net returns [delvecchio_2026_kalshi_mentions, thesis]. Documented insider wins on cheap YES include the Iran strike and Maduro contracts [mitts_ofir_2026_informed, secondary].
9. **Noise-dominated, recreational pools.** Theory predicts a reverse FLB when noise outweighs information [ottaviani_sorensen_2010_noise]. With high trader risk aversion, prices are pushed toward 0 or 1, which also gives a reverse FLB [wolfers_zitzewitz_2006_interpreting].
10. **Market maturation removes pockets.** The NHL reverse FLB vanished after three seasons [woodland_2010_nhl_reverse], and the Kalshi FLB is weakening in 2025 [burgi_deng_whelan_2025_kalshi].

**Where to avoid.** Politics, culture, tech and crypto longshots on Polymarket [cardozo_rivero_2026_polymarket_flb]. Cheap tokens in the last minutes of sports games: on Kalshi, contracts at 10-40c in the final 10 minutes almost never win [moshrefi_2026_parlays, page_2011_yogi_berra]. Parlays and combos, which are priced above the product of their legs [moshrefi_2026_parlays]. Long-dated political longshots [page_clemen_2013_calibration, zitzewitz_2026_political_bias]. Any market-order entry below 10c [dubach_2026_orderbook].

---

## (iii) Maker vs taker evidence at extreme prices

- **Kalshi.** Makers average -9.6% and takers -31.5%. Makers buy 43.5% of 1-10c contracts and 56.5% of 90-99c contracts. Makers' sub-10c purchases are still significantly negative on most horizons, and on the closing day their losses look like takers' [burgi_deng_whelan_2025_kalshi]. Across all trades, makers earn +1.12% and takers -1.12%. Makers win at 80 of 99 price levels, and takers hold 41-47% of YES volume at 1-10c [becker_2026_wealth_transfer].
- **Polymarket.** Posting a buy offer below 10c returns -3.5%, against -31.2% for accepting an ask (equal child weight). Pooled figures are -17.6% vs -22.2% [cardozo_rivero_2026_polymarket_flb]. Winners provide liquidity [akey_2026_who_wins].
- **Why makers win.** Takers self-select on extreme beliefs and pay fees [burgi_deng_whelan_2025_kalshi]. Makers charge an inventory or adverse-selection premium that is mechanically larger at low prices: half-spread is about 400 bps at mid-range and 1,300-1,800 bps below 0.10 [dubach_2026_orderbook]. The supply side is consistent with Shin [shin_1991_optimal_odds] and with Whelan's model of risk-averse liquidity suppliers [whelan_2023_risk_aversion_flb].
- **Implication.** Any longshot strategy must be tested separately for passive and aggressive execution. Quoted spreads around 10% of price at sub-10c levels can reverse a gross edge.

---

## (iv) Dynamics facts for "buy at 5c, sell at 25c" convexity trades

- **Belief volatility in liquid markets is close to rational.** Betfair in-play shows normalized excess movement of 1.046, and 1.012 after removing tiny trades. American football is highest at 1.16 [augenblick_rabin_2021_belief_movement, fulltext]. Option-implied beliefs, by contrast, move too much [augenblick_lazarus_2026_excess_movement]. Applying the movement-vs-uncertainty-reduction test to Polymarket paths is a direct way to check whether cheap tokens are "too volatile", which favours selling, or "too sticky", which favours buying.
- **Under-reaction and momentum.** With heterogeneous priors and bounded stakes, binary prices underreact to news, then show momentum and later reversal [ottaviani_sorensen_2015_underreaction]. Bookmakers react to player-absence news with lags [fischer_schmal_2024_new_info]. Bettors underreact to ordinary goals but overreact to surprising underdog goals, correcting within minutes [choi_hui_2014_surprise, abstract]. Liquid exchanges absorb major goals swiftly and fully [croxson_reade_2014_goals].
- **Persistence of uninformed shocks.** Random trades on Manifold were still visible 60 days later, fading slowly, and they persist more in thin markets [rasooly_rozzi_2025_manipulable]. A move from 5c to 25c on noise may therefore stick; one on information may keep drifting.
- **Timing is poorly priced.** Only about 1/8 of price information concerns when an event happens [fan_2026_whether_when]. Deadline ladders may misprice near rungs relative to far rungs.
- **Horizon dependence.** The bias grows with time to expiry [page_clemen_2013_calibration]. On Polymarket weather, longshot overpricing sits at long horizons and favorite overpricing near settlement [qiu_2026_weather_flb]. In sports, the last minutes are the worst time to hold cheap tokens [moshrefi_2026_parlays].
- **Costs.** Selling at 25c after buying at 5c needs depth at the exit. Displayed Polymarket prices switch to last trade when the spread exceeds 10c [polymarket_docs_resolution]. Naive volume overstates real turnover by about 2.5x on big markets and more on thin young ones [tsang_yang_2026_polymarket_election], and wash trading is up to about 45% of Sports volume [kanoria_sirolly_2025_wash, secondary].

---

## (v) Polymarket and Kalshi structural facts

- **Fees.** On Polymarket, takers pay C·feeRate·p(1−p) and makers pay nothing. feeRate is 0.05 for sports, BTC 5- and 15-minute markets, finance, tech, elections and other; 0.01 for other crypto, non-election politics, economics, culture, weather and mentions; 0 for geopolitics [polymarket_docs_fees]. Per dollar, the fee is feeRate·(1−p), close to the full rate for cheap tokens. Maker rebates are 0-15% of the taker fees generated, by volume tier [polymarket_docs_maker_rebates]. Kalshi's taker fee is 0.07·C·P(1−P); maker fees of 0.0175 apply on designated series, introduced after April 2025 [kalshi_fee_schedule, burgi_deng_whelan_2025_kalshi]. Many Cardozo et al. trades predate Polymarket's fees, and their returns exclude fees.
- **Tick.** The tick is 0.01. Third-party sources say it tightens to 0.001 beyond 0.96/0.04; this is not confirmed in official docs [polymarket_tick_size_rule]. Kalshi trades in whole cents only [burgi_deng_whelan_2025_kalshi]. Grid discreteness can build in a bias [koch_shing_2007_builtin].
- **NegRisk.** A NO share in one outcome converts to one YES in every other outcome. Conversion runs NO→YES only before settlement [polymarket_docs_negrisk, gebele_2026_exec_arbitrage]. Placeholder and "Other" outcomes have shifting definitions. Sum-of-prices arbitrage was frequent: 662 of 1,578 NegRisk markets had it, with about $40M realized across arbitrage types, April 2024-April 2025 [saguillo_2025_arbitrage].
- **Resolution.** The UMA optimistic oracle uses a ~$750 bond and a 2-hour challenge window. Disputed questions go to a DVM vote taking 4-6 days. A rare "unknown" result resolves 50/50 [polymarket_docs_resolution].
- **Liquidity rewards.** Rewards use quadratic distance-to-mid scoring and require two-sided quotes when the midpoint is below 0.10 or above 0.90 [polymarket_docs_liquidity_rewards]. Holding rewards pay about 4% APR on a few long-dated markets [polymarket_holding_rewards, secondary]. This directly offsets the Page-Clemen lockup mechanism.
- **Measurement.** Feed-inferred trade direction matches on-chain direction only about 59% of the time [dubach_2026_orderbook]. Use the on-chain taker leg: settled prints match it in 92-100% of cases [dubach_2026_trade_direction]. Mint/burn inflates volume [tsang_yang_2026_polymarket_election].

---

## (vi) Testable hypotheses for Polymarket wallet and trade data

- **H1.** Taker purchases at or below 10c have negative mean return after fees in every category except Sports and short-horizon Weather [cardozo_rivero_2026_polymarket_flb, burgi_deng_whelan_2025_kalshi, le_2026_crowd_wisdom].
- **H2.** Longshot returns are higher, possibly positive, for passive (maker) fills than for taker fills at the same price, net of spread and rewards [cardozo_rivero_2026_polymarket_flb, akey_2026_who_wins, dubach_2026_orderbook].
- **H3.** Binary head-to-head markets (two outcomes, favorite above 0.5) show no FLB or a reverse FLB; multi-outcome NegRisk events show the classic FLB, increasing in the number of child outcomes [newall_cortis_2021_review, woodland_2003_mlb_reverse, greenblatt_cassidy_2026_small_probs, cardozo_rivero_2026_polymarket_flb].
- **H4.** Cheap NO tokens (betting against "something happens") have higher returns than equally priced YES tokens [becker_2026_wealth_transfer, gebele_2026_exec_arbitrage].
- **H5.** Longshot overpricing increases with time to resolution, and is smaller in markets eligible for holding rewards [page_clemen_2013_calibration, polymarket_holding_rewards].
- **H6.** In weather temperature ladders, buckets adjacent to the favorite are underpriced in the final 12 hours [qiu_2026_weather_flb, le_2026_crowd_wisdom].
- **H7.** In sports, cheap tokens bought in the final 10 minutes of play have strongly negative returns (Yogi Berra effect); those bought mid-life are near fair [moshrefi_2026_parlays, page_2011_yogi_berra].
- **H8.** After a news-driven jump of a cheap token (e.g. 5c to 15c), returns over the following 1-24 hours are positive (momentum), except after highly surprising jumps, which partially reverse [ottaviani_sorensen_2015_underreaction, choi_hui_2014_surprise, fischer_schmal_2024_new_info].
- **H9.** Price paths of cheap tokens show normalized excess movement above 1 in thin markets and close to 1 in liquid ones [augenblick_rabin_2021_belief_movement, rasooly_rozzi_2025_manipulable].
- **H10.** Abnormally large buys of sub-10c tokens predict resolution to YES beyond price, and following them yields positive returns [delvecchio_2026_kalshi_mentions, ng_2025_price_discovery, mitts_ofir_2026_informed].
- **H11.** Longshot purchases by historically skilled wallets (out-of-sample PnL rank) earn non-negative returns, unlike the average wallet [gomez_cram_2026_informed_minority, cardozo_rivero_2026_polymarket_flb].
- **H12.** In NegRisk events where the sum of YES asks exceeds 1, the longshot legs are the overpriced ones, and their subsequent returns are lower than those of legs in events summing below 1 [saguillo_2025_arbitrage, gebele_2026_exec_arbitrage].
- **H13.** For unscheduled-event deadline ladders, near-dated rungs are underpriced relative to far-dated rungs on events that occur [fan_2026_whether_when, taleb_2018_martingale].
- **H14.** Longshot returns are worse in the highest-attention, highest-spending events (the information-aggregation effect) [ottaviani_sorensen_2010_noise, abinzano_2017_trading_activity, cardozo_rivero_2026_polymarket_flb].
- **H15.** Measured longshot returns are sensitive to the tick regime and to the price measure (last trade vs executable ask); executable-ask returns are lower [koch_shing_2007_builtin, polymarket_tick_size_rule, polymarket_docs_resolution].

---

## (vii) Sources sought but not verified, or only partly verified

- **Sauer (1998), "The Economics of Wagering Markets", JEL.** Not found via Crossref; only a corrigendum surfaced.
- **Gjerstad (2004/2005), "Risk aversion, beliefs, and prediction market equilibrium".** Not found; known only through citations in Burgi et al. and Page-Clemen.
- **Tetlock (2004) "How efficient are information markets?" and Tetlock (2008) "Liquidity and prediction market efficiency".** Not located.
- **Reichenbach & Walther (2025, 2026).** SSRN records found but abstracts and full text inaccessible. Only secondary coverage was seen ("~70% of traders negative PnL").
- **Ng, Peng, Tao & Zhou; Akey et al.; Becker (SSRN version); Bartlett & O'Hara "Adverse Selection in Prediction Markets: Evidence from Kalshi"; Yang "Skilled Liquidity Provision ... 150 Million Trades"; Adrian, Camerer & Camerer "Excess Volatility in Prediction Markets".** Records exist but SSRN blocked access. Ng and Akey are included from abstract snippets and Becker from his public write-up. The other three are not in the matrix.
- **Krause (2026) Kalshi CPI/unemployment FLB papers; Shah (2026) "Why the Last Trade Is the Wrong Price"; Swan (2026) "Miscalibration Without Tradable Alpha"; Yurchyna (2026) "Composition Shift"; Moulinier (2026); Curtin (2026); Cao (2026).** Titles found, no abstracts retrievable. Not included.
- **Gomez-Cram et al.; Sirolly & Kanoria (wash trading); Mitts & Ofir.** Included from secondary coverage only (evidence_depth: secondary).
- **Ali (1977), Shin (1993), Woodland (1994), Busche & Hall (1988), Berg & Rietz (2018).** Bibliographic records verified, abstracts not retrieved. Findings are taken from later papers' descriptions (evidence_depth: metadata).
- **Polymarket tick-size thresholds (0.96/0.04).** Not confirmed in official docs.
- **The 2024 "French whale".** No academic paper isolates it. Tsang & Yang analyse the large pro-Trump accounts and find two-sided inflows.
- **Choi & Hui (2014).** Abstract-level only. The working-paper PDF link returned HTML, and figures of 2.8% profit in press summaries were not verified.
