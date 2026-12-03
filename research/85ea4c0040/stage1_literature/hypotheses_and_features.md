# Hypothesis and feature seed list for Stage 2

Stage 1 deliverable 3. Each hypothesis names the literature it comes from (ids in
`literature_matrix.md`), the measurement used in Stage 2, and the script/table that tests it.
The longer per-pillar lists (15 + 14 items) are in `pillar_AB_notes.md` section (vi) and
`pillar_CD_notes.md` section (vii); this file is the consolidated set actually carried forward.

Results for each hypothesis are reported in `stage2_polymarket/population_findings.md` (S-series), `stage2_polymarket/archetype_catalog.md` (W-series) and `synthesis/cross_stage_synthesis.md`.

## A. Population-level hypotheses (trade and price-path data)

| ID | Hypothesis | Sources | Stage 2 test |
|---|---|---|---|
| S1 | Taker buys at ≤10c lose money after fees in aggregate | burgi_deng_whelan_2025_kalshi, cardozo_rivero_2026_polymarket_flb | `07_calibration.py` → `calib_band_role.csv` |
| S2 | At the same price band, maker (resting) long-shot buys return more than taker buys | cardozo_rivero_2026_polymarket_flb, akey_2026_who_wins | `calib_band_role.csv`, `ls_category_role.csv` |
| S3 | The sign differs by category: sports and short-horizon weather ≥ 0; politics, culture, tech, crypto targets < 0 | cardozo_rivero_2026_polymarket_flb, le_2026_crowd_wisdom, qiu_2026_weather_flb, woodland_2003_mlb_reverse | `ls_category_band.csv`, `path_ls_category_horizon.csv` |
| S4 | Cheap NO returns more than cheap YES | becker_2026_wealth_transfer, gebele_2026_exec_arbitrage | `path_ls_label_horizon.csv`, `ls_label_role.csv` |
| S5 | Long-shot overpricing grows with time to resolution | page_clemen_2013_calibration | `ls_ttd_role.csv`, `path_calib_horizon_band.csv` |
| S6 | Many-outcome (NegRisk) long-shots are worse than binary ones | greenblatt_cassidy_2026_small_probs, newall_cortis_2021_review | `ls_negrisk_band.csv`, `path_ls_negrisk_horizon.csv` |
| S7 | Fills after the outcome is effectively known look like long-shots but are a different trade | plan §5.3, polymarket_docs_resolution | `ls_ttd_role.csv` (post-decision row) |
| S8 | Cheap tokens are not excessively volatile: selling at k× entry does not beat holding once the reach probability is accounted for | zervos_johnson_alazemi_2012, clayton_2019, augenblick_rabin_2021_belief_movement | `path_expansion_rules.csv`, `ls_forward_drift_role.csv` |
| S9 | Larger long-shot clips carry more information than small ones | delvecchio_2026_kalshi_mentions, ng_2025_price_discovery | `ls_clipsize_role.csv`, `sample_population_stake_tier.csv` |
| S10 | Long-shot returns are worse in the highest-volume markets | ottaviani_sorensen_2010_noise, cardozo_rivero_2026_polymarket_flb | `ls_tier_role.csv` |

## B. Account-level hypotheses (wallet position histories)

| ID | Hypothesis | Sources | Stage 2 test |
|---|---|---|---|
| W1 | Most apparent long-shot winners are explained by one or two events; removing the best event turns ROI negative | plan §7, bailey_lopezdeprado_2014 | `09_wallet_registry.py`: `roi_ex_top1`, `roi_ex_top3`, `top_event_pnl_share` |
| W2 | A minority of wallets shows long-shot skill beyond price (hits-vs-price Z > 2 across ≥ 20 events) | gomez_cram_2026_informed_minority, mellers_2015 | registry `win_z`, `p_roi_pos` |
| W3 | Robust long-shot accounts are category specialists, not generalists | atanasov_2017, mellers_2015 | registry `top_cat_share`; dossiers |
| W4 | Robust accounts enter passively more than the population | akey_2026_who_wins | dossier maker-proxy and sample `maker_frac` |
| W5 | Active exits by robust accounts do not beat their own hold-to-resolution counterfactual on average, except in specific styles | zervos_johnson_alazemi_2012 | registry `active_vs_hold_pnl`, dossier exit analysis |
| W6 | Robust accounts size sub-Kelly and roughly constant-dollar; lucky accounts are concentrated | thorp_2006_kelly, uhrin_sir_hubacek_2021 | dossier stake-vs-price slope, `max_stake/ls_cost` |
| W7 | A material share of raw low-price fills belongs to market makers, set/bundle arbitrage, hedges or post-outcome plays | saguillo_2025_arbitrage, plan §5.3 | `sample_population_filters.csv`, registry exclusion shares |

## C. Feature seeds for the classification rubric and for later modelling

**Market features**: category; binary vs NegRisk and number of sibling outcomes; YES/NO/named side;
time to scheduled end and to realised close; volume tier; fee rate; market age at entry; whether a
scheduled catalyst exists; whether an external reference price exists (sportsbook, options,
forecast model).

**Trade features**: entry price band; maker vs taker; clip size; time to decision; entry relative
to the token's recent path (after a rise, after a fall, flat); post-decision flag.

**Position features**: stake; share of stake recovered before resolution; exit mode (hold, partial,
full exit, profit exit on a loser); realised PnL vs hold-to-resolution counterfactual; holding time.

**Account features**: number of independent events; long-shot focus share; ROI with the best one and
three events removed; hits-vs-price Z; event-cluster bootstrap probability of positive ROI;
share of quarters profitable; category concentration; YES/NO mix; two-sided share; maker rebates
and liquidity-reward income; fills per market.

## D. Design rules inherited from the sizing and evaluation literature (not tested in Stage 2)

1. Stake = Kelly on a belief shrunk toward the price, `p' = w·p_model + (1−w)·q`, with
   `w ≈ 0.2–0.35` until a long out-of-sample record exists (beygelzimer_langford_pennock_2012,
   baker_mchale_2013, uhrin_sir_hubacek_2021).
2. Size mutually exclusive outcomes jointly; apply a book-level drawdown constraint
   (busseti_ryu_boyd_2016, whitrow_2007, whelan_2024_mutually_exclusive).
3. Evaluate with hits-vs-price Z, event-clustered bootstrap of ROI and log growth, and
   mark-to-market capture net of spread; treat Sharpe and t-statistics as secondary
   (goetzmann_ingersoll_spiegel_2007, bailey_lopezdeprado_2014, whelan_2026_clv).
4. Expect long losing runs: at a 5% hit rate the expected longest losing streak in 500 bets is
   about 63 (own arithmetic in `pillar_CD_notes.md`).
5. Never trade a raw model probability at the tail; blend with the price and calibrate
   (halawi_2024, alur_2025_aia_forecaster).
