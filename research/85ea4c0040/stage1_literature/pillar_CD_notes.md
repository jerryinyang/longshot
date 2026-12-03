# Pillars C and D: synthesis notes (sizing, evaluation, exits, CLV, adjacent tail markets)

Scope: 72 sources in `pillar_CD_matrix.jsonl` (31 in Pillar C, 41 in Pillar D). 19 were read in full text, 51 at abstract level, and 2 as metadata only. Citation ids in brackets refer to matrix `id`s. Numbers marked "own calc" come from `scripts/lit_cd/kelly_tables.py` and `excl_check.py` (simple deterministic or Monte Carlo arithmetic), not from the literature.

---

## (i) Sizing

**Single binary contract.** Buying YES at all-in price q (ask plus fees) with believed probability p:

- Kelly fraction: f* = (p − q)/(1 − q). Bet only if p > q.
- Expected log growth per bet: g(f) = p·ln(1 + f(1−q)/q) + (1−p)·ln(1 − f) [kelly_1956; thorp_2006_kelly; beygelzimer_langford_pennock_2012].
- Use the executable ask, not the mid. At 4–6c a 1c spread is 15–25% of price [bryzgalova_pavlova_sikorskaya_2023].

**Fractional Kelly is belief shrinkage.** A λ-fractional Kelly stake equals full Kelly computed with the revised belief p′ = λp + (1−λ)q [beygelzimer_langford_pennock_2012, full text]. So "quarter Kelly" means "give the model 25% weight and the market price 75%". This links the stake directly to how much the model is trusted relative to Polymarket. Bayesian Kelly reaches the same place by betting on the posterior mean of p [browne_whitt_1996], so the real lever is a good prior, and the market price is the natural one.

**Why shrink harder at p ≈ 0.05.** Thorp's growth curves show that overbetting costs far more than underbetting. Betting 2× Kelly drives growth to about zero. Overestimating the edge by 2× while betting 1.5× Kelly leads to ruin [thorp_2006_kelly]. Errors in the mean (edge) matter roughly 20× more than errors in covariances [maclean_thorp_ziemba_2010]. Estimated p's give worse out-of-sample than in-sample growth, and shrunken Kelly beats raw Kelly on real betting data [baker_mchale_2013; chu_wu_swartz_2018; metel_2018]. At longshot prices the relative error in p is large: an absolute error of 2–3 points on p = 0.05–0.08 can wipe out the whole edge. Own calc, q = 0.05:

| believed p̂ | true p | Kelly multiple | growth per bet (true) | optimum |
|---|---|---|---|---|
| 0.08 | 0.06 | 1.0 | −0.0020 | +0.0010 |
| 0.08 | 0.06 | 0.5 | +0.0008 | +0.0010 |
| 0.08 | 0.06 | 0.25 | +0.0009 | +0.0010 |
| 0.10 | 0.06 | 1.0 | −0.0092 | +0.0010 |
| 0.10 | 0.06 | 0.25 | +0.0009 | +0.0010 |
| 0.08 | 0.05 (no edge) | 0.25 | −0.0005 | 0 |

Quarter Kelly keeps about 90% of the attainable growth when the model overstates p by 1.3–1.7×, while full Kelly turns growth negative. Even with a correct p, growth per bet is tiny. At q = 0.05 and p = 0.075 (a 50% ROI edge), f* = 2.6% and g = 0.0057 per bet. Edges here are high-ROI but low-growth.

**Rules supported by the literature.**
1. Default to 0.2–0.35 Kelly on model probabilities, tuned out of sample [uhrin_sir_hubacek_2021, which found tuned fractional Kelly best or near-best across three sports. Plain Kelly and max-Sharpe "often led to ruin".]
2. Shrink p toward the market before sizing, which is the same rule [beygelzimer_langford_pennock_2012]. The weight on the model should rise only with a proven out-of-sample track record.
3. Add a portfolio drawdown constraint. Busseti et al. show E[(r′b)^−λ] ≤ 1 with λ = log β/log α guarantees P(wealth ever < α) < β. It is convex, it reduces to fractional Kelly for a single binary bet, and it beats fractional Kelly at equal risk with many outcomes (growth 0.047 vs 0.035 at β = 0.1) [busseti_ryu_boyd_2016]. Alternatively, scale exposure to the surplus above a high-water-mark floor [grossman_zhou_1993].
4. Per-event caps. Max-bet caps were inconclusive in backtests [uhrin_sir_hubacek_2021]. A cap is still justified when the p estimate has model-wide correlated error, which independent-bet Kelly ignores.

**Simultaneous and mutually exclusive bets.** Concurrent open positions must be optimized jointly [whitrow_2007]. For exclusive outcomes (one candidate wins), the log-optimal solution follows from the KKT conditions [metel_2018 uses the Smoczynski–Tomkins algorithm; primary paper not retrieved]:
- Rank outcomes by p_i/q_i.
- Include outcome i while p_i/q_i > R = (1 − Σ_S p)/(1 − Σ_S q), where S is the set of outcomes already included.
- Stake f_i = p_i − q_i·R.

Own calc check, with prices summing to 1.04 (p = .50/.30/.12/.08, q = .58/.34/.07/.05): only the two longshots are bought, at 5.6% and 3.5%. Separate single-bet Kelly gives 5.4% and 3.2%. The joint solution is slightly more aggressive [whelan_2024_mutually_exclusive], and that aggression loses more if the probability estimates are not genuinely better than the market. Overlapping contracts (e.g., "X wins" and "X wins by >N") need sizing on the joint outcome space [jacot_mochkovitch_2023]. Grant et al. add a timing rule: a Kelly bettor should delay entry only if prices are expected to move in their favour [grant_johnstone_kwon_2008].

## (ii) Ruin, losing streaks, evaluation statistics

**Streaks** (own calc). Probability of losing the next n bets is (1−h)^n. The expected longest losing run in N bets is about ln(Nh)/(−ln(1−h)).

| hit rate h | P(20 straight losses) | P(50 straight) | E[longest run], 500 bets | E[longest run], 1000 bets |
|---|---|---|---|---|
| 0.02 | 0.67 | 0.36 | ~114 | ~148 |
| 0.05 | 0.36 | 0.08 | ~63 | ~76 |
| 0.10 | 0.12 | 0.005 | ~37 | ~44 |
| 0.25 | 0.003 | ~0 | ~17 | ~19 |

**Drawdowns.** In the diffusion approximation, fraction c of Kelly gives P(wealth ever ≤ x·start) = x^(2/c − 1). Half Kelly keeps 3/4 of the growth while the chance of ever halving falls from 1/2 to 1/8 [thorp_2006_kelly]. Jumps in binary payoffs make this optimistic. Own Monte Carlo (q = 0.05, p = 0.075, 1000 bets), probability of a 50% peak-to-trough drawdown: 1.00 at full Kelly, 0.91 at half, 0.14 at quarter. Median terminal wealth ×312, ×89 and ×15 respectively. Full-Kelly paths are extremely dispersed: 700 bets each with a 14% edge can still turn $1000 into $18 [maclean_thorp_ziemba_2010].

**Evaluation.** Per-bet returns at q = 0.05 have skew of about 3.7 and raw kurtosis of about 15 (own calc). The t-statistic, the Sharpe ratio and its normal-theory confidence interval are therefore unreliable, and Sharpe can be gamed by payoff shaping [goetzmann_ingersoll_spiegel_2007]. The number of bets needed for t ≈ 2 on mean return (own calc) is:
- about 2,256 at q = 0.05, p = 0.06 (20% ROI);
- about 444 at q = 0.05, p = 0.075;
- about 204 at q = 0.10, p = 0.15.

Recommended statistics:
1. **Hits-vs-price test.** Compute Z = (Σy_i − Σq_i)/√Σq_i(1−q_i) over all bets, where y_i is the outcome and q_i the entry price (Poisson-binomial). This is the cleanest test of longshot underpricing. Own calc on Angelini et al.'s out-of-sample result (175 bets, implied 9.8%, realized 17.7%) gives z ≈ 3.5, assuming similar prices across bets.
2. **Paired scoring.** Compare model and market Brier or log scores on the same events.
3. **Realized log growth**, with event-clustered bootstrap confidence intervals. Resample events, not fills, because outcomes are correlated.
4. **Deflated or probabilistic Sharpe** with an honest count of strategy variants tried. Its kurtosis term penalizes lottery payoffs [bailey_lopezdeprado_2014].
5. **A utility-based (MPPM-like) score** rather than Sharpe [goetzmann_ingersoll_spiegel_2007].

## (iii) Hold to resolution vs early exit

**Baseline.** If the price is a martingale under the true measure, optional stopping makes every exit rule EV-neutral before costs. Take-profits and free-rolls then only reshape variance (fewer zeros, capped upside) and pay the spread twice. Fixed-cost round trips are never optimal for martingale-like diffusions, and can be optimal under mean reversion [zervos_johnson_alazemi_2012]. Volatility alone is not evidence of mispricing: binaries can be very volatile and still arbitrage-free [clayton_2019 contra taleb_2018_martingale]. Liquid Betfair in-play prices are close to martingale on average (normalized excess movement 1.012 after dropping tiny trades), but US football reaches 1.16 [augenblick_rabin_2021].

**Conditions under which early exit adds EV rather than just reducing variance:**
1. **Overreaction after the spike.** The bid exceeds your updated fair value. Evidence: overreaction to highly surprising events [choi_hui_2014]; reversal after salient jumps [bali_cakici_whitelaw_2011]; streak overreaction [wheatcroft_2020]; open-to-close line moves reversed by outcomes [moskowitz_2021]. Contrary evidence: underreaction to late longshot goals [angelini_deangelis_singleton_2022]. The direction must be measured per category, e.g., with the Augenblick–Rabin statistic or threshold-crossing tests [richard_vecer_2021].
2. **The edge was a lag that has closed.** The price has caught up to fair value [kaunitz_zhong_kreiner_2017]. Remaining EV is about zero, but capital stays locked. Freeing it for new positive-EV bets raises geometric growth (capital velocity).
3. **Capital lockup.** Long-dated contracts carry a favourite–longshot bias that fades toward expiry. Exploitation is cancelled by a 15–25% discount rate [page_clemen_2013]. Use annualized edge: (p/q − 1)/T.
4. **Kelly rebalancing.** As the price rises toward p, f* shrinks and the position exceeds its target. Trimming to the new f* is the principled form of "free-rolling". The formal exit rule is: sell (part) when p_t < bid_t − fees, or when the current holding exceeds f*(p_t, bid_t).
5. **Behavioural guard.** Cash-out availability makes people bet bigger [bennett_2024_cashout]. A planned exit never justifies a larger stake.

## (iv) Closing line value

- Consensus closing prices are well calibrated (expected accuracy 45.9% vs realized 44.4%). Betting stale outliers against consensus earned 6.2% over 672 bets until the bookmakers limited the accounts [kaunitz_zhong_kreiner_2017].
- In NBA data, CLV ranks bets correctly, but three of five positive-CLV deciles still lost money. Only the top decile (~+11%) was clearly profitable. Early bets on heavy underdogs get CLV "for free" yet still lose [whelan_2026_clv, practitioner].
- Line moves are partly overreaction [moskowitz_2021].
- No peer-reviewed study was found that directly links CLV to long-run profit. Claims such as "r = 0.85" come from unverifiable promotional pages.

Polymarket translation:
- Define "close" as the de-vigged mid just before the information event (game start, debate, polling release), or a fixed horizon (24h or 7d after entry) for long-dated markets.
- Require CLV greater than the spread plus fees.
- CLV converges with far fewer bets than P&L, which suits longshots, where hit-rate statistics need thousands of bets.
- Be most sceptical of CLV earned on the longshot side.

## (v) Adjacent domains: traps vs opportunities

**Traps (tails overpriced).**
- Lottery-like options earn 10–50% per week less [boyer_vorkink_2014]. Calls on lottery stocks earn 10–20% per month less, more so in high sentiment [byun_kim_2016].
- Demand pressure moves implied volatility, with the effect scaled by unhedgeable variance [bollen_whaley_2004; garleanu_pedersen_poteshman_2009].
- Index puts are expensive [bondarenko_2014]. Volatility risk premium: straddles lose about 3% per week [coval_shumway_2001; bakshi_kapadia_2003].
- Tail hedges bleed and depend on timing [ilmanen_2012; ilmanen_thapar_tummala_2021; israelov_2017].
- Equity analogues: lottery stocks [barberis_huang_2008; bali_cakici_whitelaw_2011; kumar_2009].
- Deal-break risk is overpriced: arbitrageurs earn about 4% per year [mitchell_pulvino_2001] or 0.6–0.9% per month [baker_savasoglu_2002].
- Options spanning political events are dear [kelly_pastor_veronesi_2014].
- Retail 0DTE and weekly options lose money; spreads average 12.6% [beckmeyer_branger_gayda_2023; bryzgalova_pavlova_sikorskaya_2023].
- Long-dated prediction-market longshots are overpriced [page_clemen_2013]. Misperception drives the favourite–longshot bias [snowberg_wolfers_2010].

**Opportunities (tails underpriced or conditional).**
- Scheduled catalysts with noisy signals: straddles 3 days before earnings earn +3.34% [gao_xing_zhang_2018].
- Persistent, observable tail risk is underpriced [chen_gan_vasquez_2024].
- Lottery anomalies weaken or reverse when holders are in gains [an_wang_wang_yu_2020], and lottery demand is seasonal [doran_jiang_peterson_2011].
- Peer-to-peer exchanges with risk-averse crowds show a reverse favourite–longshot bias. On Betfair EPL, longshots at p ≤ 0.14–0.24 were underpriced, with 51.9% gross out-of-sample ROI on 175 bets [angelini_deangelis_singleton_2022]. Theory: higher risk aversion biases prices toward the extremes [wolfers_zitzewitz_2006].
- Exchanges show smaller biases than bookmakers [smith_paton_vaughanwilliams_2006].
- Clean public news is priced fast, so no edge there [croxson_reade_2014].

## (vi) Model and expert forecasters vs market prices at the tails

- **Skilled humans.** Skilled humans persist [mellers_2015]. Recalibrated team polls beat markets, most of all early in long questions [atanasov_2017]. Averages must be extremized [baron_2014], but only when forecasters draw on independent information [lichtendahl_2017].
- **Language models trail markets.** A retrieval LM scored Brier .179 vs crowd .149 (Polymarket subset .172 vs .127). It beats the crowd only when the crowd sits between 0.3 and 0.7, and underperforms on questions the crowd puts below .05 because it hedges toward 0.5 [halawi_2024]. Superforecasters scored 0.096 vs the best LM's 0.122 [karger_2025_forecastbench]. An RL-tuned model scored 0.190 vs Polymarket's 0.151, despite a simulated ROI above 10% [turtel_2025_outcome_rl]. A strong agentic system underperforms liquid-market consensus, but its ensemble with the price beats the price, and Platt scaling or extremization is essential [alur_2025_aia_forecaster]. LM ensembles improve by 17–28% when anchored on the human median [schoenegger_2024].
- **Backtests leak** [paleka_2026_pitfalls].
- **Implication.** A raw LM fair-value engine will systematically say longshots are more likely than the price, producing false YES signals exactly where this project trades. A decorrelated residual model can profit even when it is less accurate than the market [hubacek_sir_2022].

## (vii) Transferable hypotheses and design rules

1. **H1 – Size from shrunk beliefs.** Stake = Kelly on p′ = w·p_model + (1−w)·q, with w ≈ 0.2–0.35 until 300+ out-of-sample bets justify more [beygelzimer_langford_pennock_2012; baker_mchale_2013; uhrin_sir_hubacek_2021; thorp_2006_kelly].
2. **H2 – Book-level drawdown constraint.** Use RCK with α = 0.5, β ≤ 0.1 on all concurrent positions, and joint KKT sizing for exclusive outcomes [busseti_ryu_boyd_2016; whitrow_2007; whelan_2024_mutually_exclusive].
3. **H3 – Price-anchored engines only.** Never trade raw LM probabilities. Blend with the price, extremize or Platt-scale, and validate on live or pre-cutoff data [halawi_2024; alur_2025_aia_forecaster; baron_2014; paleka_2026_pitfalls].
4. **H4 – Long-dated trap.** Avoid buying longshots priced 0.05–0.30 with more than ~100 days to resolution, especially political ones, unless the annualized edge clears 15–25% [page_clemen_2013; kelly_pastor_veronesi_2014].
5. **H5 – Pre-catalyst pocket.** Enter shortly before scheduled, discrete, noisy catalysts. Event uncertainty is underpriced there, and time decay or lockup is minimal [gao_xing_zhang_2018; israelov_2017].
6. **H6 – Reverse-FLB pocket.** In two- or three-outcome sports markets with deep, sophisticated liquidity, test whether p ≤ 0.15–0.25 longshots win more often than priced. Replicate on Polymarket before sizing [angelini_deangelis_singleton_2022; wolfers_zitzewitz_2006; smith_paton_vaughanwilliams_2006].
7. **H7 – Avoid hype.** Skip longshots on retail-salient, high-attention or sentiment-peak topics and same-day expiries. Use attention and sentiment as negative filters [byun_kim_2016; boyer_vorkink_2014; beckmeyer_branger_gayda_2023; kumar_2009].
8. **H8 – Don't chase spikes.** Do not enter right after a salient jump, and take profit into spikes where the category's excess-movement statistic is above 1 [bali_cakici_whitelaw_2011; choi_hui_2014; augenblick_rabin_2021].
9. **H9 – Fade narrative streaks.** After narrative-driven runs, the out-of-favour longshot may be cheap [wheatcroft_2020; moskowitz_2021].
10. **H10 – Exit rule.** Sell when p_t < bid − fees, or trim to the current f*. Under martingale prices, hold to resolution. Never pay the spread twice without an overreaction or opportunity-cost reason [zervos_johnson_alazemi_2012; clayton_2019; page_clemen_2013].
11. **H11 – Stale-quote edges.** Use consensus or cross-venue prices (sportsbooks, options-implied probabilities) as fair value, and buy Polymarket longshots that lag them. Expect fast decay and capacity limits [kaunitz_zhong_kreiner_2017; bester_martinez_rosu_2021].
12. **H12 – Avoid disaster and deal-break longshots** unless there is specific evidence; their premium is an insurance premium [bondarenko_2014; mitchell_pulvino_2001; ilmanen_2012]. The exception is persistent, observable hazards [chen_gan_vasquez_2024].
13. **H13 – Measure edge with CLV and hits-vs-price.** Primary metrics: CLV net of spread, the Poisson-binomial hits-vs-price Z, and realized log growth with event-clustered bootstrap. Report deflated Sharpe as secondary [whelan_2026_clv; bailey_lopezdeprado_2014; goetzmann_ingersoll_spiegel_2007].
14. **H14 – Concentration check.** Before treating a cheap longshot as mispriced in political markets, check whether a single large wallet sets the price [rothschild_sethi_2016].

## (viii) Sources looked for but not verified

- **Smoczynski & Tomkins (2010).** Only secondary descriptions were found (via metel_2018 and Whelan CEPR DP 18060); the algorithm above is presented as the standard KKT solution and was checked numerically.
- **Not located.** Ni ("Stock option returns: a puzzle"). The intended Baltussen et al. options paper could not be identified.
- **Metadata only, not in the matrix.** Lo (2002) "The Statistics of Sharpe Ratios"; Taleb (2013) comment on Ilmanen; Shiryaev, Xu & Zhou (2008) "Thou shalt buy and hold"; Schilling (1990) "The Longest Run of Heads"; Satopää et al. (2014) logit aggregation; Wolfers & Zitzewitz (2004) JEP.
- **Partial access.** Baker & McHale's shrinkage formula: the PDF was blocked by a bot wall. Byun & Kim and Choi & Hui: only IDEAS summaries.
- **FDA binary events.** No peer-reviewed study of option pricing around FDA decisions was retrieved; only an NBER abstract on "FDA hedges" (Jorring, Lo & Philipson 2017) noting low correlation of approval risk with markets. That item was left out of the matrix as marginal.
- **CLV.** No peer-reviewed CLV-predicts-profit study was found. Pinnacle and Buchdahl material was found only via secondary or promotional pages.
- **Universa/Spitznagel** practitioner tail-hedging performance was not retrieved.
- **Tooling problems.** The OpenAlex free daily budget was exhausted mid-review (shared IP), and Semantic Scholar returned HTTP 429. Later searches used Crossref, the arXiv API and web search, so recall on SSRN-only working papers is lower.
