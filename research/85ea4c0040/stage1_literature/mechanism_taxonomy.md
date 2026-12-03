# Taxonomy of long-shot edge mechanisms

Stage 1 deliverable 2. Citation ids refer to `literature_matrix.md` / `literature_matrix.csv`.
Each entry says what the mechanism is, who is on the other side, how strong the evidence is,
and what it implies for a Polymarket long-shot buyer.

Evidence grades: **A** = replicated in several venues with large samples; **B** = one or two
solid studies, or strong data in a neighbouring market; **C** = theory, small samples, or
practitioner-only.

---

## Part 1: Negative-EV traps (what to avoid)

| # | Trap | Mechanism | Who profits | Grade | Key sources |
|---|---|---|---|---|---|
| T1 | **Generic cheap-contract buying by market order** | Probability over-weighting and lottery preference make retail demand for 1–10c contracts exceed supply at fair prices; liquidity suppliers charge an adverse-selection and inventory premium that is mechanically large relative to a small price | Makers / liquidity providers | A | snowberg_wolfers_2010_flb, burgi_deng_whelan_2025_kalshi, cardozo_rivero_2026_polymarket_flb, becker_2026_wealth_transfer, dubach_2026_orderbook |
| T2 | **Long-dated long-shots** | Capital lockup: nobody is paid to short a 5c contract and wait a year for 5c, so overpricing persists and grows with time to expiry | Patient NO holders, holding-reward recipients | A− | page_clemen_2013_calibration, zitzewitz_2026_political_bias, kelly_pastor_veronesi_2014 |
| T3 | **"Something dramatic happens" YES contracts** (politics, geopolitics, culture, tech, crypto price targets) | Salience and narrative demand; about three quarters of yes/no markets resolve No; YES side is the retail side | Base-rate NO sellers | B+ | cardozo_rivero_2026_polymarket_flb, becker_2026_wealth_transfer, fan_2026_whether_when, byun_kim_2016 |
| T4 | **Many-outcome events with deep tails** | Each extra implausible outcome attracts some lottery demand; sum of YES prices exceeds 1; overpricing concentrates in the long tail | NegRisk NO-side converters, set arbitrageurs | B+ | greenblatt_cassidy_2026_small_probs, saguillo_2025_arbitrage, gebele_2026_exec_arbitrage, newall_cortis_2021_review |
| T5 | **Late-game / last-minute cheap tokens** | "It ain't over till it's over" over-optimism; in-play 10–40c contracts in the final minutes almost never win | In-play makers | B | moshrefi_2026_parlays, page_2011_yogi_berra |
| T6 | **Parlays / combos** | Priced above the product of the legs; fee rate is the highest tier | Combo market makers | B | moshrefi_2026_parlays, polymarket_docs_fees |
| T7 | **Tail insurance and disaster premia** | Buyers pay for convexity that hedges their other risks; the seller earns a risk premium | Insurance sellers | A (other markets) | bondarenko_2014, coval_shumway_2001, ilmanen_2012, mitchell_pulvino_2001 |
| T8 | **Chasing a spike** | Entering after a salient jump buys the overreaction; lottery features (recent max return) predict low subsequent returns | Whoever sold the spike | B | bali_cakici_whitelaw_2011, choi_hui_2014, moskowitz_2021 |
| T9 | **Raw model probabilities at the tail** | Language-model and other uncalibrated forecasters hedge toward 0.5, so they say every long-shot is cheap | The market | B+ | halawi_2024, karger_2025_forecastbench, turtel_2025_outcome_rl, paleka_2026_pitfalls |
| T10 | **Over-betting a real edge** | At p≈0.05 a small error in p flips EV; full Kelly on an overstated edge has negative growth | — | A (theory + data) | thorp_2006_kelly, maclean_thorp_ziemba_2010, baker_mchale_2013 |
| T11 | **Costs at the extreme** | Taker fee per dollar ≈ feeRate·(1−p), i.e. almost the full rate on cheap tokens; half-spread 13–18% of mid below 10c; paying the spread twice on an early exit | Makers, protocol | B+ | polymarket_docs_fees, dubach_2026_orderbook, zervos_johnson_alazemi_2012 |
| T12 | **Illusory volume and stale prints** | Mint/burn double counting and wash trading overstate depth; displayed price can be a last trade far from the executable ask | — | B | tsang_yang_2026_polymarket_election, kanoria_sirolly_2025_wash, dubach_2026_trade_direction |

## Part 2: Candidate positive-EV regimes (what to search for in Stage 2)

| # | Regime | Mechanism | Who is on the other side | Grade | Key sources | Stage 2 signature to look for |
|---|---|---|---|---|---|---|
| P1 | **Passive entry** (resting bids at long-shot prices) | The maker collects the spread and the adverse-selection premium instead of paying it; panic or impatient sellers hit bids | Impatient takers closing or dumping positions | A− (return gap is replicated; whether the maker long-shot is *positive* is open) | cardozo_rivero_2026_polymarket_flb, burgi_deng_whelan_2025_kalshi, akey_2026_who_wins | Maker share of long-shot buys; maker vs taker ROI at the same price |
| P2 | **Two-outcome head-to-head sports** | Reverse FLB: risk-averse or favourite-loving crowds push the favourite's price too high; sophisticated two-sided liquidity | Favourite backers | B+ | woodland_2003_mlb_reverse, woodland_2010_nhl_reverse, borghesi_2012_nfl_reverse, angelini_deangelis_singleton_2022, cardozo_rivero_2026_polymarket_flb | Sports underdog buyers at 10–25c pre-game; hit rate vs price |
| P3 | **Short-horizon weather ladders** | Prices too extreme close to settlement (calibration slope < 1): the favourite bucket is overpriced, neighbours are cheap | Favourite-bucket buyers | B (two recent working papers, one practitioner-scale test) | le_2026_crowd_wisdom, qiu_2026_weather_flb | Wallets spraying several adjacent temperature buckets in the last 24h |
| P4 | **Cheap NO** (NO tokens priced 1–10c, i.e. betting against a heavy YES favourite) | YES is the retail side at both extremes; a 1c NO is sold by YES-chasers | YES buyers at 90c+ | B− (practitioner scale, Kalshi) | becker_2026_wealth_transfer, gebele_2026_exec_arbitrage | YES vs NO split of long-shot buys and returns |
| P5 | **Stale or lagging quotes** | A faster reference price exists (sportsbook consensus, options-implied probability, model nowcast, another venue); the resting ask has not moved | Slow makers | B | kaunitz_zhong_kreiner_2017, bester_martinez_rosu_2021, fischer_schmal_2024_new_info | Taker long-shot buys with immediate positive mark-to-market; entries clustered around news |
| P6 | **Under-reaction then momentum** | Heterogeneous priors with bounded stakes: price moves only part of the way on news | Anchored holders | B− (theory + sports evidence) | ottaviani_sorensen_2015_underreaction, angelini_deangelis_singleton_2022 | Buys after a first jump (e.g. 3c→8c) that continue to drift up |
| P7 | **Scheduled noisy catalysts** | Event uncertainty under-priced shortly before a discrete information release; no lockup cost | Sellers of pre-event convexity | B (options) | gao_xing_zhang_2018, israelov_2017 | Entries 1–3 days before a scheduled event, exits into the release |
| P8 | **Unscheduled "by date X" events that do occur** | Timing is poorly priced; markets predicted only about half of occurring events a day ahead | Base-rate NO sellers (who win most of the time) | C+ (needs selection skill) | fan_2026_whether_when, mitts_ofir_2026_informed | Concentrated, large, well-timed YES buys in geopolitics; domain specialists |
| P9 | **Informed or skilled flow** | A small share of accounts earns most profits; abnormal-size trades in thin contracts carry information | Uninformed makers | B | gomez_cram_2026_informed_minority, delvecchio_2026_kalshi_mentions, ng_2025_price_discovery, mellers_2015 | Persistent wallet-level skill out of sample; copy-ability of their entries |
| P10 | **Persistent observable hazard** | Slow-moving, visible risk is under-priced relative to salient jump risk | Inattentive holders | C+ | chen_gan_vasquez_2024 | Long-shots whose hazard rate is observable (injury, weather pattern, vote counts) |
| P11 | **Convexity / early exit when prices overshoot or capital is scarce** | Not a source of EV under martingale prices; adds EV only with overreaction at the exit, a closed lag edge, or high opportunity cost of locked capital | Late chasers | B (conditions well defined) | zervos_johnson_alazemi_2012, clayton_2019, augenblick_rabin_2021_belief_movement, page_clemen_2013_calibration | Compare realised PnL of early exits with the hold-to-resolution counterfactual |
| P12 | **Thin, neglected, small-event markets** | Equal-event weighting turns the Polymarket long-shot return positive; the losses sit in heavily traded, many-child events | Nobody in particular: low attention | C+ | cardozo_rivero_2026_polymarket_flb, ottaviani_sorensen_2010_noise, rasooly_rozzi_2025_manipulable | ROI by market volume tier and by number of sibling outcomes |

## Part 3: Reading the two lists together

1. **The default sign is negative.** Every large modern dataset finds that buying cheap contracts
   at the ask loses money on average (T1). A long-shot strategy needs a *reason* from Part 2; price
   alone is not a signal.
2. **Execution style is a first-order variable.** The maker/taker gap at long-shot prices
   (roughly 20–28 points of return in two venues) is larger than most category effects. P1 is
   less an "edge" than a precondition.
3. **Category and structure decide the sign.** Reverse FLB shows up where the market is
   two-outcome, short-dated and professionally quoted (P2, P3); classic FLB is strongest where
   the market is many-outcome, long-dated and narrative-driven (T2–T4).
4. **Side matters.** Evidence points to YES being the over-bought side at both extremes (T3, P4).
5. **Information edges exist but are concentrated** in a small share of accounts (P8, P9) and are
   the hardest to replicate; the structural pockets (P1–P4) are the easiest to test.
6. **Exits do not create EV by themselves** (P11). Take-profit rules must be justified by
   measured overreaction or by capital velocity, and they pay the widest spreads on the book.
7. **Sizing is where a real edge is most easily destroyed** (T10): shrink beliefs toward the price,
   size exclusive outcomes jointly, and cap per-event exposure.
