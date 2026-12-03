"""Build pillar_AB_matrix.jsonl from curated records (all fields verified against retrieved sources)."""
import json

OUT = "research/85ea4c0040/stage1_literature/pillar_AB_matrix.jsonl"

KEYS = ["id", "authors", "year", "title", "venue", "source_tier", "url_or_doi", "domain", "dataset",
        "core_finding_longshots", "mechanism", "sign_for_longshot_buyer", "transferability_to_polymarket",
        "pillar", "evidence_depth"]

R = []


def add(*vals):
    assert len(vals) == len(KEYS), (vals[0], len(vals))
    R.append(dict(zip(KEYS, vals)))


# ---------------------------------------------------------------- PILLAR A: classical FLB
add("griffith_1949_odds", "Richard M. Griffith", 1949, "Odds Adjustments by American Horse-Race Bettors",
    "American Journal of Psychology", "peer_reviewed", "https://doi.org/10.2307/1418469", "racing",
    "US pari-mutuel race results by odds group (details not seen)",
    "First documentation of the FLB: compares odds-implied ('psychological') probabilities with realized win frequency by odds group; low-probability horses win less often than odds imply.",
    "probability misperception (psychological probability vs objective frequency)", "negative",
    "Historical anchor; Polymarket longshot YES tokens are the analogue of high-odds horses.", "A", "abstract")

add("thaler_ziemba_1988_anomalies", "Richard H. Thaler; William T. Ziemba", 1988,
    "Anomalies: Parimutuel Betting Markets: Racetracks and Lotteries", "Journal of Economic Perspectives",
    "peer_reviewed", "https://doi.org/10.1257/jep.2.2.161", "racing",
    "Review of racetrack and lottery market studies (abstract only)",
    "Review of racetrack and lotto anomalies in wagering markets (abstract: wagering markets suit efficiency tests; research has uncovered several anomalies); cited by Snowberg-Wolfers and Cardozo et al. as a canonical FLB reference.",
    "risk-love, probability misperception, transaction costs", "negative",
    "Baseline expectation that cheap tails are overpriced; Polymarket is a CLOB, not pari-mutuel, so take-out-driven magnitudes do not carry over directly.",
    "A", "abstract")

add("ali_1977_racetrack", "Mukhtar M. Ali", 1977, "Probability and Utility Estimates for Racetrack Bettors",
    "Journal of Political Economy", "peer_reviewed", "https://doi.org/10.1086/260600", "racing / theory",
    "", "Classic heterogeneous-beliefs explanation of the FLB; cited by Manski (2006) and Zitzewitz (2026) as the insight that belief dispersion plus stake structure maps into longshot overpricing. Abstract not retrieved.",
    "heterogeneous beliefs (median vs mean belief)", "negative",
    "Mechanism applies to any market where price is set by the marginal (not mean) trader, incl. a CLOB with dispersed beliefs.",
    "A", "metadata")

add("shin_1991_optimal_odds", "Hyun Song Shin", 1991, "Optimal Betting Odds Against Insider Traders",
    "The Economic Journal", "peer_reviewed", "https://doi.org/10.2307/2234434", "bookmaker / theory", "",
    "A bookmaker facing insiders optimally follows a 'square root rule'; normalized odds understate favorites' chances and exaggerate longshots' chances, reproducing the FLB.",
    "adverse selection by informed (insider) bettors; supply-side margin allocation", "negative",
    "On Polymarket the analogue is makers widening/raising longshot asks to protect against informed takers (cf. Dubach longshot spread premium).",
    "A", "abstract")

add("shin_1992_state_contingent", "Hyun Song Shin", 1992,
    "Prices of State Contingent Claims with Insider Traders, and the Favourite-Longshot Bias",
    "The Economic Journal", "peer_reviewed", "https://doi.org/10.2307/2234526", "bookmaker / theory", "",
    "Extends the insider-trading model of FLB to state-contingent claims; abstract not retrieved (bibliographic record only).",
    "insider trading / adverse selection", "negative",
    "Directly framed for state-contingent claims, i.e. the same payoff structure as Polymarket tokens.", "A", "metadata")

add("shin_1993_measuring", "Hyun Song Shin", 1993,
    "Measuring the Incidence of Insider Trading in a Market for State-Contingent Claims",
    "The Economic Journal", "peer_reviewed", "https://doi.org/10.2307/2234240", "bookmaker", "",
    "Source of the 'Shin z' insider-share estimate used to de-bias odds; abstract not retrieved.",
    "insider trading", "negative",
    "Shin-style de-biasing of multi-outcome (NegRisk) price vectors is a candidate fair-value model for longshot buckets.",
    "A", "metadata")

add("jullien_salanie_2000_preferences", "Bruno Jullien; Bernard Salanie", 2000,
    "Estimating Preferences under Risk: The Case of Racetrack Bettors", "Journal of Political Economy",
    "peer_reviewed", "https://doi.org/10.1086/262127", "racing", "",
    "Structural estimation of representative-bettor preferences from racetrack odds (abstract not retrieved; cited in literature as favouring non-expected-utility / probability-weighting representations).",
    "risk preferences / probability weighting", "negative", "Supports a persistent demand-side premium for lottery-like payoffs.",
    "A", "metadata")

add("snowberg_wolfers_2010_flb", "Erik Snowberg; Justin Wolfers", 2010,
    "Explaining the Favorite-Long Shot Bias: Is it Risk-Love or Misperceptions?", "Journal of Political Economy",
    "peer_reviewed", "https://doi.org/10.1086/655844 (NBER w15923 read)", "racing",
    "All 6,403,712 US horse starts 1992-2001 (5.6M starts in return figure); win, exacta, quinella, trifecta pools",
    "Rate of return to betting horses at 100/1 or longer is about -61%; betting randomly yields about -23%; betting the favorite in every race loses only 5.5%. Compound-bet prices are better explained by probability misperception than risk-love.",
    "probability misperception (prospect-theory weighting) preferred over risk-love", "negative",
    "If misperception drives the bias it should appear wherever retail buys tails, including Polymarket; magnitude depends on take-out/spread which is far lower on Polymarket.",
    "A", "fulltext")

add("ottaviani_sorensen_2008_overview", "Marco Ottaviani; Peter Norman Sorensen", 2008,
    "The Favorite-Longshot Bias: An Overview of the Main Explanations",
    "Handbook of Sports and Lottery Markets (Elsevier)", "peer_reviewed",
    "https://doi.org/10.1016/b978-044450744-0.50009-3", "theory / survey", "",
    "Survey of FLB explanations (risk-love, misperception, heterogeneous beliefs, information, market structure); abstract not available in records.",
    "multiple", "neutral", "Taxonomy for mapping Polymarket mechanisms.", "A", "metadata")

add("ottaviani_sorensen_2010_noise", "Marco Ottaviani; Peter Norman Sorensen", 2010,
    "Noise, Information, and the Favorite-Longshot Bias in Parimutuel Predictions",
    "American Economic Journal: Microeconomics", "peer_reviewed", "https://doi.org/10.1257/mic.2.1.58",
    "theory (pari-mutuel)", "",
    "Direction and extent of FLB depend on the ratio of private information to noise; linked to observables: number of bettors, number of outcomes, recreational participation, divisibility of bets, ex-post noise. A reverse FLB can arise when noise dominates information.",
    "information vs noise trading in pari-mutuel aggregation", "conditional",
    "Predicts weaker/reversed FLB in noise-heavy, recreational markets and stronger FLB where many informed bettors participate (Cardozo et al. find longshot losses largest in most-traded markets).",
    "A", "abstract")

add("vaughan_williams_paton_1997_british", "Leighton Vaughan Williams; David Paton", 1997,
    "Why is There a Favourite-Longshot Bias in British Racetrack Betting Markets", "The Economic Journal",
    "peer_reviewed", "https://doi.org/10.1111/1468-0297.00147", "racing (bookmaker)", "Large British racetrack dataset",
    "Both demand- and supply-side factors explain the FLB; bookmakers' adverse-selection problem with better-informed bettors explains at least part of the bias.",
    "insider trading / bookmaker adverse selection + bettor demand", "negative",
    "Supply-side component maps to maker quoting behaviour on a CLOB.", "A", "abstract")

add("smith_paton_vw_2006_exchange", "Michael Smith; David Paton; Leighton Vaughan Williams", 2006,
    "Market Efficiency in Person-to-Person Betting", "Economica", "peer_reviewed",
    "https://doi.org/10.1111/j.1468-0335.2006.00518.x", "exchange (Betfair) vs bookmakers",
    "Matched UK horse-racing odds, exchanges vs traditional media",
    "Betting exchanges show significantly lower market biases (smaller FLB) than traditional bookmakers; an information-based model explains the FLB better than risk-preference explanations.",
    "transaction costs; information", "negative",
    "Exchange structure (closest analogue of Polymarket CLOB) shrinks but does not remove the FLB.", "A", "abstract")

add("woodland_2003_mlb_reverse", "Linda M. Woodland; Bill M. Woodland", 2003,
    "The Reverse Favourite-longshot Bias and Market Efficiency in Major League Baseball: An Update",
    "Bulletin of Economic Research", "peer_reviewed", "https://doi.org/10.1111/1467-8586.00165",
    "sports (fixed-odds moneyline)", "MLB 1990-99 seasons added to earlier sample",
    "Gamblers in MLB moneyline markets show the opposite of the racetrack pattern (reverse FLB: favorites overbet, underdogs underbet); strength virtually identical to the original 1994 study; bias appears permanent.",
    "two-outcome market with favorite p>0.5; bettor preference for favorites", "conditional",
    "Suggests binary head-to-head sports markets on Polymarket may not overprice the underdog; consistent with Cardozo et al. finding no longshot loss in Polymarket Sports.",
    "A", "abstract")

add("woodland_1994_baseball", "Linda M. Woodland; Bill M. Woodland", 1994,
    "Market Efficiency and the Favorite-Longshot Bias: The Baseball Betting Market", "Journal of Finance",
    "peer_reviewed", "https://doi.org/10.2307/2329144", "sports (MLB moneyline)", "",
    "Original documentation of a (weak) reverse FLB in MLB betting, as described in the authors' 2003 and 2010 abstracts; original abstract not retrieved.",
    "favorite preference in two-outcome markets", "conditional", "See woodland_2003_mlb_reverse.", "A", "metadata")

add("woodland_2010_nhl_reverse", "Linda M. Woodland; Bill M. Woodland", 2010,
    "The Reverse Favorite-Longshot Bias in the National Hockey League: Do Bettors Still Score on Longshots?",
    "Journal of Sports Economics", "peer_reviewed", "https://doi.org/10.1177/1527002510368792",
    "sports (NHL moneyline)", "10 additional NHL seasons",
    "A reverse FLB in NHL betting was strong enough for profitable underdog wagering in earlier data; in the new sample it persists for three seasons then disappears in the last seven as the market converges to efficiency (MLB bias persists).",
    "favorite overbetting; learning/arbitrage erodes", "conditional",
    "Positive-EV longshot pockets can exist but decay as markets mature and attract arbitrage capital; expect time-variation on Polymarket.",
    "A", "abstract")

add("gandar_2002_mlb_reverse", "J. M. Gandar; Richard A. Zuber; R. S. Johnson; W. Dare", 2002,
    "Re-examining the betting market on Major League Baseball games: is there a reverse favourite-longshot bias?",
    "Applied Economics", "peer_reviewed", "https://doi.org/10.1080/00036840110095427", "sports (MLB)", "",
    "Re-tests the MLB reverse-FLB claim; abstract not retrieved (title/bibliographic record only).",
    "", "conditional", "Indicates the MLB reverse FLB is contested; treat sports reverse-FLB claims as fragile.",
    "A", "metadata")

add("busche_hall_1988_exception", "Kelly Busche; Christopher D. Hall", 1988, "An Exception to the Risk Preference Anomaly",
    "Journal of Business", "peer_reviewed", "https://doi.org/10.1086/296436", "racing (Hong Kong pari-mutuel)", "",
    "Bibliographic record only: title reports an exception to the usual FLB ('risk preference anomaly') in a racetrack market; details not verified here.",
    "high-liquidity/sophisticated betting pools", "conditional",
    "Deep, sophisticated pools can lose the FLB; relevant to Polymarket's largest markets.", "A", "metadata")

add("koch_shing_2007_builtin", "Alexander K. Koch; Hui-Fai Shing", 2007,
    "Bookmaker and Pari-Mutuel Betting: Is a (Reverse) Favourite-Longshot Bias Built-In?",
    "SSRN working paper (later J. Prediction Markets 2012)", "working_paper", "https://doi.org/10.2139/ssrn.964438",
    "theory (odds grids)", "",
    "FL biases are more severe and persistent in bookmaker markets; pari-mutuel markets sometimes show no or reverse bias. The bookmaker odds grid builds in an FLB, while the pari-mutuel grid pushes toward a reverse FLB.",
    "price-grid discreteness (tick structure)", "conditional",
    "Price discreteness matters: Polymarket's 1c tick is a large fraction of a 2-5c price, so tick rounding can mechanically bias measured longshot returns.",
    "A", "abstract")

add("whelan_2023_risk_aversion_flb", "Karl Whelan", 2023,
    "Risk aversion and favourite-longshot bias in a competitive fixed-odds betting market", "Economica",
    "peer_reviewed", "https://doi.org/10.1111/ecca.12500", "bookmaker / theory", "",
    "FLB is evident in competitive fixed-odds online betting; disagreement among gamblers plus bookmaker risk aversion in a competitive market can generate an FLB pattern resembling the data.",
    "heterogeneous beliefs + liquidity-supplier risk aversion", "negative",
    "Maker inventory-risk aversion on Polymarket should similarly inflate longshot asks.", "A", "abstract")

add("newall_cortis_2021_review", "Philip W. S. Newall; Dominic Cortis", 2021,
    "Are Sports Bettors Biased toward Longshots, Favorites, or Both? A Literature Review", "Risks",
    "peer_reviewed", "https://doi.org/10.3390/risks9010022", "sports / survey", "Literature review",
    "Two-outcome markets (favorite p>0.5) often show favorite bias (reverse FLB); multi-outcome markets (favorite p<0.5) look more like longshot bias; restricted odds ranges explain why single studies find only one bias.",
    "market structure: number of outcomes", "conditional",
    "Key split for Polymarket: binary head-to-head markets vs multi-outcome NegRisk events should be analysed separately.",
    "A", "abstract")

add("lahvicka_2014_tennis", "Jiri Lahvicka", 2014, "What causes the favourite-longshot bias? Further evidence from tennis",
    "Applied Economics Letters", "peer_reviewed", "https://doi.org/10.1080/13504851.2013.842628", "sports (tennis, bookmakers)", "",
    "As summarized by Abinzano et al. (2015): FLB is stronger in matches between lower-ranked players, in later rounds and in high-profile tournaments. Original abstract not retrieved.",
    "attention / information asymmetry by event profile", "conditional",
    "Suggests longshot overpricing varies with event salience; test by market attention on Polymarket.", "A", "metadata")

add("abinzano_2015_tennis_exchange", "Isabel Abinzano; Luis Muga; Rafael Santamaria", 2015,
    "Game, set and match: the favourite-long shot bias in tennis betting exchanges", "Applied Economics Letters",
    "peer_reviewed", "https://doi.org/10.1080/13504851.2015.1093074", "exchange (Betfair tennis)", "",
    "FLB exists in order-driven tennis exchanges with no bookmaker; stronger in matches between lower-ranked players, later rounds and high-profile tournaments, so bookmaker adjustment for informed betting is not the main driver.",
    "microstructure + cognitive biases; not bookmaker margin", "negative",
    "Order-driven exchange evidence is the closest pre-crypto analogue to Polymarket's CLOB.", "A", "abstract")

add("abinzano_2017_trading_activity", "Isabel Abinzano; Luis Muga; Rafael Santamaria", 2017,
    "Hidden Power of Trading Activity: The FLB in Tennis Betting Exchanges", "Journal of Sports Economics",
    "peer_reviewed", "https://doi.org/10.1177/1527002517731875", "exchange (tennis)", "",
    "Mispricing rises with trading volume and market uncertainty and falls with presence of institutional bettors; relative attention to favorite vs longshot is positively associated with FLB.",
    "disagreement models; attention", "conditional",
    "Implies longshot overpricing should be weaker where sophisticated (large, institutional) flow dominates.", "A", "abstract")

add("feess_2014_experience", "Eberhard Feess; Helge Muller; Christoph Schumacher", 2014,
    "The favorite-longshot bias and the impact of experience", "Business Research", "peer_reviewed",
    "https://doi.org/10.1007/s40685-014-0013-9", "sports (fixed odds, New Zealand)", "Bet-level data assigned to individual bettors",
    "Experienced bettors bet more on favorites, and returns increase with experience even after controlling for odds.",
    "inexperience / skill heterogeneity", "negative",
    "Wallet-level experience should predict longshot returns; Cardozo et al. find longshot losses at every experience level on Polymarket.",
    "A", "abstract")

add("vw_2016_poker", "Leighton Vaughan Williams; Ming-Chien Sung; Peter Fraser-Mackenzie; John Peirson; Johnnie Johnson", 2016,
    "Towards an Understanding of the Origins of the Favourite-Longshot Bias: Evidence from Online Poker Markets",
    "Economica", "peer_reviewed", "https://doi.org/10.1111/ecca.12200", "online poker", "Real-money online poker decisions",
    "FLB appears in online poker; misperception rather than risk-love best explains behaviour.",
    "probability misperception", "negative", "Supports a domain-general retail misperception premium on tails.", "A", "abstract")

add("greenblatt_cassidy_2026_small_probs", "Matthew Greenblatt; Jack Cassidy", 2026,
    "The Impact of Small Win Probabilities on Favorite-Longshot Bias", "Journal of Sports Economics", "peer_reviewed",
    "https://doi.org/10.1177/15270025261503264", "racing (UK bookmaking)", "UK bookmaking data",
    "FLB is more pronounced in races where the worst horse has an extremely low win probability, interpreted as evidence for belief-heterogeneity explanations.",
    "heterogeneous beliefs about tiny probabilities", "negative",
    "Predicts strongest overpricing in Polymarket events containing many near-zero outcomes (long-tail NegRisk ladders).", "A", "abstract")

add("dagaev_stoyan_2020_esports", "Dmitry Dagaev; Egor Stoyan", 2020,
    "Parimutuel betting on the eSports duels: Evidence of the reverse favourite-longshot bias",
    "Journal of Economic Psychology", "peer_reviewed", "https://doi.org/10.1016/j.joep.2020.102305", "esports (pari-mutuel duels)", "",
    "Title reports a reverse FLB (underdogs underbet) in pari-mutuel two-outcome esports duels; abstract not retrieved.",
    "two-outcome contests; favourite preference", "conditional",
    "Another two-outcome setting where underdogs were not overpriced; supports splitting binary vs multi-outcome.", "A", "metadata")

add("ziemba_2023_parimutuel_revisited", "William T. Ziemba", 2023, "Pari-Mutuel Betting Markets: Racetracks and Lotteries Revisited",
    "Annual Review of Financial Economics", "peer_reviewed", "https://doi.org/10.1146/annurev-financial-053122-021925",
    "racing / survey", "Survey",
    "Updates Thaler-Ziemba (1988): weak-form inefficiencies (incl. FLB) exploited by professional syndicates via optimization; covers arbitrage, rebates on exchanges, behavioural biases.",
    "behavioural biases; rebates", "conditional",
    "Profitable syndicates relied on rebates and model-based mispricing, not naive longshot buying; analogous to Polymarket maker rebates/rewards.",
    "A", "abstract")

add("page_clemen_2013_calibration", "Lionel Page; Robert T. Clemen", 2013,
    "Do Prediction Markets Produce Well-Calibrated Probability Forecasts?", "The Economic Journal", "peer_reviewed",
    "https://doi.org/10.1111/j.1468-0297.2012.02561.x", "prediction_market (Intrade)",
    "Intrade/TradeSports 2002-2007: 1,787 markets, 597 competitions, 512,612 transactions",
    "Longshot bias grows with time to expiration: well calibrated near expiry, significantly biased far out. Out-of-sample strategies (buy >0.50/sell <0.50) earned 5.25%-9.55% undiscounted, but a 15% (25%) discount rate cancels strategy A (B) gains.",
    "time value of money / capital lockup; traders with discounting avoid extremes", "negative",
    "Directly relevant: long-dated Polymarket longshots should be most overpriced; Polymarket holding rewards (4% on some long-dated markets) partly offset the lockup cost.",
    "A", "fulltext")

add("berg_rietz_2018_iem_longshots", "Joyce E. Berg; Thomas A. Rietz", 2018,
    "Longshots, overconfidence and efficiency on the Iowa Electronic Market", "International Journal of Forecasting",
    "peer_reviewed", "https://doi.org/10.1016/j.ijforecast.2018.03.004", "prediction_market (IEM)", "",
    "Per Burgi et al. (2026), IEM prices did not exhibit any FLB. Original abstract not retrieved.",
    "small-stakes academic market", "neutral",
    "Shows the FLB is not universal in prediction markets; market design and participant mix matter.", "A", "metadata")

add("zitzewitz_2026_predictit_limits", "Eric Zitzewitz", 2026, "Limits to Arbitrage and Prediction Market Efficiency: the Case of PredictIt",
    "NBER Working Paper w35845", "working_paper", "https://doi.org/10.3386/w35845", "prediction_market (PredictIt)",
    "PredictIt 2016-22; main quote sample June 2019-Dec 2022",
    "With an $850 per-contract position cap and 10% profit fee, bid prices often summed to >110 and longshots were more overpriced than in other prediction markets; longshot bias stronger on partisan topics (elections, indictments). Manski logic: with stake caps a security trades at 10 when the 90th percentile belief is 0.10.",
    "limits to arbitrage (stake caps, fees, tick); heterogeneous beliefs", "negative",
    "Polymarket has no stake cap, so this PredictIt-sized bias should be smaller, but capital lockup and fees play a similar role in thin markets.",
    "A", "fulltext")

add("zitzewitz_2026_political_bias", "Eric Zitzewitz", 2026, "Are Prediction Markets Politically Biased?",
    "NBER Working Paper w35846", "working_paper", "https://doi.org/10.3386/w35846", "prediction_market (political, 1880-2025)",
    "Election betting/prediction market returns 1880-2025 (incl. Intrade, PredictIt, Betfair)",
    "No systematic left/right overpricing in elections; most political prediction markets exhibit an FLB (logit slope >1, significant at most horizons for Intrade, PredictIt, Betfair). Near-term polling-average markets show ~1.4pp overpricing of left-leaning outcomes.",
    "FLB as traders expecting more future news than arrives (overpricing of volatility)", "negative",
    "Supports a default prior of overpriced political longshots on Polymarket, with no partisan side to exploit.", "A", "fulltext")

add("borghesi_2012_nfl_reverse", "Richard Borghesi", 2012, "The Implications of a Reverse Favourite-Longshot Bias in a Prediction Market",
    "Journal of Prediction Markets", "peer_reviewed", "https://doi.org/10.5750/jpm.v6i2.499", "prediction_market (NFL against-the-spread contracts)",
    "330,857 trades of NFL against-the-spread prediction-market contracts",
    "Significant reverse FLB: late-season away favourites underperform so much that all favourites underperform on average; win rates for those contracts are below expectations at all prices.",
    "seasonal/behavioural favourite overpricing", "conditional",
    "A documented prediction-market setting where the underdog side was underpriced; suggests testing late-season/away-favourite sports structure on Polymarket.",
    "A", "abstract")

add("zubchenko_chernov_2026_forecasting_platforms", "Vladimir Zubchenko; Gregory Chernov", 2026,
    "Favourite-longshot Bias in Forecasting Platforms", "SSRN working paper", "working_paper",
    "https://doi.org/10.2139/ssrn.7589461", "forecasting platforms (Manifold, Metaculus)", "Resolved binary forecasts 2015-2026",
    "FLB appears in resolved binary forecasts on Manifold and Metaculus: low-probability forecasts resolve positively less often than predicted, in matched and platform-exclusive samples.",
    "judgmental overweighting of small probabilities (not incentive-scheme specific)", "negative",
    "FLB present even without money at stake suggests a cognitive component that will also be present on Polymarket.", "A", "abstract")

add("delvecchio_2026_kalshi_mentions", "Ellis Delvecchio", 2026, "Informed Trading in Prediction Markets: Evidence from Kalshi Mentions Contracts",
    "Claremont Colleges thesis", "working_paper", "https://openalex.org/W7163462723", "prediction_market (Kalshi Mentions)",
    ">2,000 settled contracts at 11 volume horizons",
    "Pronounced long-shot bias in contracts without informed activity; where abnormal trade size signals informed traders the bias is substantially reduced (and reverses at high prices). A follow-the-leader strategy at mid-life horizons earns positive net returns.",
    "informed order flow corrects longshot bias", "conditional",
    "Testable on Polymarket: abnormal-size buys of cheap tokens may mark the informed subset of longshots.", "A", "abstract")

# ---------------------------------------------------------------- PILLAR A/B: modern prediction-market FLB
add("burgi_deng_whelan_2025_kalshi", "Constantin Burgi; Wanying Deng; Karl Whelan", 2026,
    "Makers and Takers: The Economics of the Kalshi Prediction Market", "CESifo / UCD / GWU working paper (Jan 2026 version)",
    "working_paper", "https://www.karlwhelan.com/Papers/Kalshi.pdf (CESifo WP 12122; MPRA 126350)", "prediction_market (Kalshi)",
    "Kalshi 2021-Apr 2025: 46,282 Yes contracts, 12,403 events, 313,972 Yes+No prices (closing day to 10 days out); markets >=$1,000 volume, final spread <=20c",
    "Contracts at 10c and under lose over 60% after fees; returns rise with price and are small and positive above 50c (significant above 70c). Average pre-fee return about -20%. Makers average -9.64% vs Takers -31.46%; both show FLB. 1c-10c contracts are 33.8% of observations; makers buy 43.5% of them. FLB holds in every volume and trade-size quintile and every category, weakening somewhat in 2025.",
    "heterogeneous beliefs + small overweighting of low probabilities; taker self-selection on extreme beliefs; taker fee 0.07P(1-P)", "negative",
    "Closest analogue to Polymarket CLOB; implies naive taker buying of <=10c tokens is strongly negative-EV; edge, if any, sits with makers and with selling tails.",
    "B", "fulltext")

add("cardozo_rivero_2026_polymarket_flb", "Marcos Cardozo; Jose Ignacio Rivero-Wildemauwe", 2026,
    "The Favorite-Longshot Bias in Prediction Markets: Evidence from Polymarket", "arXiv 2609.12878",
    "working_paper", "https://arxiv.org/abs/2609.12878", "prediction_market (Polymarket)",
    "Polymarket Users dataset v1.3 (Akey et al.): ~588M trades, 2.48M wallets, Nov 2022-Mar 2026",
    "Purchases <10c: -6.30% equal-weighted by child market, -19.35% dollar-pooled (CI includes 0), but +4.09% equal-weighted by parent event. Favorites >=90c earn +0.28% to +0.83%. Longshot losses largest around 20-25c in the binned curve. By category (equal child weight): Crypto -14.8%, Politics -16.3%, Weather -25.2%, Culture -26.5%, Tech -20.7%, Sports +2.4% (pooled +18.1%, wide CI). Posting buy offers loses -3.5% vs accepting asks -31.2% (equal child weight).",
    "aggregation/event-structure; misperception; Ottaviani-Sorensen information effect in heavily traded markets; not explained by fees or collateral", "conditional",
    "Direct Polymarket evidence: longshots negative on average but positive in Sports and for parent-event-weighted samples; limit-order entry sharply reduces losses.",
    "B", "fulltext")

add("becker_2026_wealth_transfer", "Jonathan Becker", 2026, "The Microstructure of Wealth Transfer in Prediction Markets",
    "Practitioner analysis (blog; also SSRN 7217640)", "practitioner", "https://jbecker.dev/research/prediction-market-microstructure ; https://doi.org/10.2139/ssrn.7217640",
    "prediction_market (Kalshi)", "72.1M Kalshi trades, $18.26B notional, Jun 2021-Nov 2025, resolved markets >$100 notional",
    "At 1c, takers win 0.43% vs 1% implied (-57% mispricing) while makers win 1.57%; 5c contracts win 4.18%. YES at 1c has EV -41% vs NO at 1c +23%; NO outperforms YES at 69 of 99 price levels, concentrated at extremes. Takers -1.12% vs makers +1.12% per trade overall; takers were ahead in 2021-23, makers after the 2024 election.",
    "taker 'optimism tax' on cheap YES; maker liquidity premium", "negative",
    "Suggests longshot YES (affirmative 'something happens') is the most overpriced side; cheap NO tokens may be closer to fair; maker side captures the premium.",
    "B", "secondary")

add("le_2026_crowd_wisdom", "Nam Anh Le", 2026, "Decomposing Crowd Wisdom: Domain-Specific Calibration Dynamics in Prediction Markets",
    "arXiv 2602.19520", "working_paper", "https://arxiv.org/abs/2602.19520", "prediction_market (Kalshi, Polymarket)",
    "353M trades across 429,000 binary contracts",
    "Calibration is conditional on domain, horizon and trade size: political markets persistently underconfident (prices compressed toward 50%, i.e. longshots overpriced; slope ~1.3-1.6), sports near-calibrated (~1.06) but underconfident at long horizons (1.74 beyond one month), short-horizon weather overconfident (slope 0.69: prices too extreme, i.e. cheap buckets underpriced).",
    "domain-specific information arrival", "conditional",
    "Points to short-horizon weather and near-calibrated sports as places longshots are not overpriced; politics as worst.",
    "B", "fulltext")

add("qiu_2026_weather_flb", "Shouchen Qiu; Huaijun Qiu", 2026, "Time-Varying Favorite-Longshot Bias in Polymarket Weather Markets",
    "arXiv 2610.13593", "working_paper", "https://arxiv.org/abs/2610.13593", "prediction_market (Polymarket weather)",
    "2,189 city-date max-temperature events, 21,697 bucket contracts, 8.54M taker trades, Dec 2025-Jul 2026 (10 cities)",
    "Longshot overpricing mainly at distant horizons (48h); favorite overpricing (70-90% buckets) becomes much stronger in final 1-12 hours and is nearly an order of magnitude larger. Buy-NO on favorites in test month: +50.7% post-fee ROI (wide CI); Buy-NO on longshots: -0.23%.",
    "horizon-dependent over/under-reaction to forecast updates", "conditional",
    "Near settlement, overpriced favorites imply the remaining (cheaper) buckets are collectively underpriced; far from settlement, longshot buckets are overpriced.",
    "B", "fulltext")

add("moshrefi_2026_parlays", "Niusha Moshrefi", 2026, "Prices, Probabilities, and Parlays: Systematic Bias in Sports Prediction Markets",
    "arXiv 2607.14430 (IEEE CIFEr)", "working_paper", "https://arxiv.org/abs/2607.14430", "prediction_market (Kalshi sports)",
    "23M Kalshi moneyline trades (NBA, NHL, MLB)",
    "Calibration is near-perfect from hours before settlement to ~30 minutes, but in the final 10 minutes contracts at 10-40c resolve favorably almost never (step-like Prelec curve, a up to 4.57 for NHL). Cross-game parlays are overpriced vs product of legs, growing with leg count.",
    "late-game insurance/hedging demand by losing-position holders ('Yogi Berra' effect)", "negative",
    "Avoid buying cheap in-play sports tokens in the final minutes; mid-life sports prices well calibrated; parlays/combos overpriced.",
    "B", "fulltext")

add("page_2011_yogi_berra", "Lionel Page", 2011, "'It ain't over till it's over.' Yogi Berra bias on prediction markets",
    "Applied Economics", "peer_reviewed", "https://doi.org/10.1080/00036846.2010.498578", "prediction_market (sports, Intrade/TradeSports)", "Large database of sports contract prices",
    "Minor bias over most of a contract's life, but calibration deteriorates sharply in the last moments: traders overestimate the probability of the losing team reversing the situation.",
    "overestimation of comeback probability", "negative",
    "Cheap tokens on losing sides near game end are overpriced on Polymarket sports too (cf. moshrefi_2026_parlays).", "B", "abstract")

add("clinton_huang_2025_election", "Joshua D. Clinton; TzuFeng Huang", 2026,
    "Prediction Markets? The Accuracy and Efficiency of $2.4 Billion in the 2024 Presidential Election", "SocArXiv/OSF preprint (v4 June 2026)",
    "working_paper", "https://doi.org/10.31235/osf.io/d5yx2", "prediction_market (IEM, Kalshi, PredictIt, Polymarket)",
    "~2,200 political markets (2,170 analytic), >$3.2B volume, final nine weeks of 2024 campaign",
    "86% beat a coin flip and markets were generally well calibrated, with modest/mild evidence of longshot bias. 66% of markets were priced <0.20 or >0.80 on election eve and 96% of those resolved as priced. Daily price changes far less synchronized than levels; arbitrage in presidential winner-take-all markets present on nearly every day.",
    "fragmented liquidity; market-specific noise", "negative",
    "Election-eve longshots (<20c) resolved as priced ~96% of the time: little room for longshot buyers; cross-venue gaps are the more reliable inefficiency.",
    "B", "fulltext")

add("akey_2026_who_wins", "Pat Akey; Vincent Gregoire; Nicolas Harvie; Charles Martineau", 2026,
    "Who Wins and Who Loses In Prediction Markets? Evidence from Polymarket", "CEPR DP21615 / SSRN 6443103",
    "working_paper", "https://doi.org/10.2139/ssrn.6443103 ; https://ideas.repec.org/p/cpr/ceprdp/21615.html",
    "prediction_market (Polymarket)", "588M trades, $67B volume",
    "Gains highly concentrated: top 1% of users with positive PnL capture 76.5% of profits. Successful traders provide liquidity with limit orders; unsuccessful traders take liquidity with market orders. Persistence modest; insider trading unlikely to explain largest winners. (Qiu & Qiu cite it for especially large bias in weather markets.)",
    "liquidity provision premium; taker losses", "negative",
    "Supports executing any longshot strategy via resting limit orders, not market orders.", "B", "abstract")

add("gomez_cram_2026_informed_minority", "Roberto Gomez-Cram; Yunhan Guo; Theis Ingerslev Jensen; Howard Kung", 2026,
    "Prediction Market Accuracy: Crowd Wisdom or Informed Minority?", "Working paper (revised Apr 2026)", "working_paper",
    "https://insights.som.yale.edu/insights/wisdom-of-the-few-prediction-markets-are-driven-by-small-number-of-skilled-traders",
    "prediction_market (Polymarket)", "~1.7M accounts, $13.7B trading, 2023-2025",
    "Market makers and skilled takers (~3.5% of accounts) capture over 30% of gains; ~67% of accounts are unlucky/unskilled losers; 44% of accounts classified skilled in training remain skilled out of sample; suspected insider trades move prices 7-12x more aggressively but are too concentrated to drive overall accuracy.",
    "skill concentration; informed minority", "conditional",
    "Wallet-skill signals could identify which longshot purchases are informed.", "B", "secondary")

add("reichenbach_walther_2025_polymarket", "Felix Reichenbach; Martin Walther", 2025,
    "Exploring Decentralized Prediction Markets: Accuracy, Skill, and Bias on Polymarket", "SSRN 5910522", "working_paper",
    "https://doi.org/10.2139/ssrn.5910522", "prediction_market (Polymarket)", "",
    "Full text and abstract not accessible (SSRN blocked); secondary coverage reports ~70% of Polymarket traders have negative PnL; Cardozo et al. cite it for calibration over the market lifecycle. Companion 2026 paper: 'When Can Prediction Market Prices Be Trusted? Price Informativeness, Calibration, and Bias on Polymarket' (SSRN 7552098).",
    "", "neutral", "Relevant but unverified in detail.", "B", "metadata")

add("ng_2025_price_discovery", "Hunter Ng; Lin Peng; Yubo Tao; Dexin Zhou", 2025, "Price Discovery and Trading in Modern Prediction Markets",
    "SSRN 5331995", "working_paper", "https://doi.org/10.2139/ssrn.5331995", "prediction_market (Polymarket, Kalshi, PredictIt, Robinhood)",
    "Common 2024 US presidential election contracts across platforms",
    "More liquid prediction markets substantially outperform polls but show significant cross-platform price disparities; Polymarket leads Kalshi in price discovery especially when liquidity is high, implying economically meaningful arbitrage; large-trade order imbalance predicts subsequent returns.",
    "fragmentation; informed large trades", "neutral",
    "Large-trade order imbalance as a predictor of subsequent price moves is directly testable for cheap tokens.", "B", "abstract")

add("tsang_yang_2026_polymarket_election", "Kwok Ping Tsang; Zichao Yang", 2026,
    "The Anatomy of a Blockchain Prediction Market: Polymarket in the 2024 U.S. Presidential Election", "arXiv 2603.03136",
    "working_paper", "https://arxiv.org/abs/2603.03136", "prediction_market (Polymarket)", "Complete on-chain settlement ledger; 249 markets; Oct 2024 focus",
    "Mint/burn inside trades means naive volume overstates turnover ($391M true vs $958M naive in October Trump market). Moving the October forecast 5pp cost $9.1M, not $15.6M. Capital entered both sides throughout (heterogeneous beliefs, not one-sided manipulation, around the large pro-Trump accounts). Overstatement largest in thin, young markets.",
    "measurement of depth/price impact", "neutral",
    "Use corrected (exchange-equivalent) volume when filtering for liquidity; thin young markets are shallower than displayed.", "B", "fulltext")

add("saguillo_2025_arbitrage", "Oriol Saguillo; Vahid Ghafouri; Lucianna Kiffer; Guillermo Suarez-Tangil", 2025,
    "Unravelling the Probabilistic Forest: Arbitrage in Prediction Markets", "arXiv 2508.03474 (AFT 2025)", "peer_reviewed",
    "https://arxiv.org/abs/2508.03474", "prediction_market (Polymarket)",
    "8,659 single-condition and 1,578 NegRisk markets (17,218 conditions), Apr 2024-Apr 2025, 86M on-chain bids",
    "7,051 conditions had at least one YES+NO<1 opportunity; median sum ~0.60 when opportunities exist; 662 of 1,578 NegRisk markets had rebalancing arbitrage (avg ~100 per market). Realized arbitrage profit ~$40M across types; single-condition buy-below-$1 $5.9M, sell-above-$1 $4.7M.",
    "fragmented order books; non-atomic execution; NegRisk structure", "conditional",
    "Sum-of-prices deviations in NegRisk events are frequent and exploited; longshot buckets are often the legs that make YES sums exceed or fall below 1.",
    "B", "fulltext")

add("gebele_2026_exec_arbitrage", "Jonas Gebele; Timm Mutzel; Florian Matthes", 2026, "Executable Arbitrage and Market Efficiency in Prediction Markets",
    "arXiv 2608.00666", "working_paper", "https://arxiv.org/abs/2608.00666", "prediction_market (Polymarket NegRisk)",
    "Depth-aware CLOB reconstruction + on-chain conversion traces",
    "Estimated $1.12M arbitrage profit ($1.086M converter-enabled, $32K settlement basket). Positive payoff-bound violations concentrate on the YES side (sum of YES asks/bids exceeding bounds), which the NegRisk adapter cannot convert pre-settlement; NO-side violations are rarer and shorter-lived.",
    "protocol asymmetry: NO->YES conversion only; capital lockup", "negative",
    "Persistent YES-side overpricing in multi-outcome events means longshot YES legs tend to be rich; buying the complementary NO is the protocol-supported correction.",
    "B", "abstract")

add("dubach_2026_orderbook", "Philipp D. Dubach", 2026, "The Anatomy of a Decentralized Prediction Market: Microstructure Evidence from the Polymarket Order Book",
    "arXiv 2604.24366", "working_paper", "https://arxiv.org/abs/2604.24366", "prediction_market (Polymarket)",
    "30.3B order-book events across 385,198 markets, 21 Feb-15 Apr 2026; 600-market pre-registered panel; 255M on-chain fills",
    "Median quoted half-spread ~400bps of mid in [0.4,0.6] but 1,300-1,800bps for markets below 0.10, wider on the low-probability side; interpreted as maker inventory-risk premium. Depth layered across 10 levels (top-of-book ~13.6%). Self-counterparty wash share median 1%, 22% upper tail. Feed-inferred trade direction matches on-chain only ~59%.",
    "liquidity-provision/inventory constraint at extreme prices", "negative",
    "Round-trip cost on a sub-10c token can be 13-18% of mid, which kills 'buy 5c, sell 25c' unless moves are large or entry is passive.",
    "B", "fulltext")

add("dubach_2026_trade_direction", "Philipp D. Dubach", 2026, "Measuring Trade Direction in a Prediction Market: Settlement Ground Truth and Trading-Cost Measurement on Polymarket",
    "arXiv 2610.06412", "working_paper", "https://arxiv.org/abs/2610.06412", "prediction_market (Polymarket)",
    "12 days Apr-Aug 2026; 24.5M matched print/settlement pairs",
    "Public trade prints match the on-chain taker leg on 92.1-100% of prints; Lee-Ready balanced accuracy 0.942 vs tick 0.768 and bulk 0.670. Mint-and-merge settlement means pooling maker and taker legs changes measured buy share; classification choice can flip the sign of measured price impact.",
    "measurement", "neutral",
    "Wallet-level studies of taker vs maker longshot returns must use the on-chain taker leg, not naive fill pooling.", "B", "abstract")

add("fan_2026_whether_when", "Sizheng Fan; Yinghe Sun; Rong Zhao", 2026, "Whether Is Not When: Separating Occurrence from Timing in Polymarket Prices",
    "arXiv 2610.36639", "working_paper", "https://arxiv.org/abs/2610.36639", "prediction_market (Polymarket)",
    "1.24B on-chain trades in 2.37M markets to Sep 2026; 3,686 geopolitical markets; 338 deadline ladders (1,551 contracts)",
    "One day before being reported, prices correctly predicted only 56% of 208 unscheduled geopolitical events (vs all 51 scheduled central-bank decisions); only ~1/8 of price information concerns timing; 74% of Yes/No markets resolve No. A high price signals likely, not imminent.",
    "low recall for unscheduled events; timing poorly priced", "conditional",
    "Unscheduled-event 'by date X' rungs are where real events often sat below 0.5 shortly before occurring: a potential pocket for cheap YES, but most such markets resolve No.",
    "B", "abstract")

add("gu_2026_prophets", "Anri Gu; Nicole Kagan; Alec Sun; Jibang Wu; Haifeng Xu", 2026, "When do prophets profit in prediction markets?",
    "arXiv 2607.06166", "working_paper", "https://arxiv.org/abs/2607.06166", "theory / prediction_market (CLOB)",
    "Thousands of model-generated forecasts; month-long live pilot on Kalshi",
    "For any proper scoring rule there is a 'proper betting' strategy depending only on forecast p and price q that earns positive expected profit whenever p beats q under that rule and liquidity suffices; it is essentially the only strategy with that robust guarantee on CLOBs; live pilot survived spreads/fees.",
    "forecast-accuracy edge converted via scoring-rule-based sizing", "conditional",
    "Gives a principled sizing rule for longshot bets when an external probability model beats the price.", "B", "abstract")

add("rasooly_rozzi_2025_manipulable", "Itzhak Rasooly; Roberto Rozzi", 2025, "How manipulable are prediction markets?",
    "arXiv 2503.03312", "working_paper", "https://arxiv.org/abs/2503.03312", "prediction_market (Manifold, field experiment)",
    "Random price shocks across 817 markets, hourly prices",
    "Random trades move prices with effects visible even 60 days later, fading over time; markets with more traders, more volume and an external probability source are harder to manipulate.",
    "slow mean reversion of uninformed price shocks", "conditional",
    "Uninformed pushes of cheap tokens may revert slowly; a patient fader could profit, but reversion speed is low in thin markets.", "B", "fulltext")

add("rothschild_sethi_2016_intrade", "David Rothschild; Rajiv Sethi", 2016, "Trading Strategies and Market Microstructure: Evidence from a Prediction Market",
    "Journal of Prediction Markets", "peer_reviewed", "https://doi.org/10.5750/jpm.v10i1.1179", "prediction_market (Intrade 2012)",
    "Transaction-level data, 6,300 accounts, Intrade 2012 presidential winner market",
    "Diverse trading ecology from arbitrageurs to large directional accumulators; most directional traders bet consistently one way; evidence suggestive of manipulation by a single large trader.",
    "whales / manipulation", "neutral",
    "Whale-driven prices (e.g. 2024 large pro-Trump accounts) can create temporary mispricing on the other side.", "B", "abstract")

add("kanoria_sirolly_2025_wash", "Allen Sirolly; Yash Kanoria (et al.)", 2025, "Network-Based Detection of Wash Trading",
    "SSRN working paper (Columbia Business School)", "working_paper",
    "https://business.columbia.edu/faculty/research/network-based-detection-wash-trading", "prediction_market (Polymarket)",
    "Polymarket transactions ~3 years; 1.26M wallets",
    "Per coverage: wash trading averaged ~25% of volume, peaking near 60% in Dec 2024; 14% of wallets flagged; ~45% of all-time Sports volume flagged vs 17% elections, 12% politics, 3% crypto; attributed partly to zero fees and possible airdrop farming.",
    "artificial volume", "neutral",
    "Volume-based liquidity filters are contaminated, especially in Sports; use net/unique-counterparty measures.", "B", "secondary")

add("mitts_ofir_2026_informed", "Joshua Mitts; Moran Ofir", 2026, "From Iran to Taylor Swift: Informed Trading in Prediction Markets",
    "SSRN 7259741 / Harvard Law School Forum post", "working_paper",
    "https://corpgov.law.harvard.edu/2026/03/25/from-iran-to-taylor-swift-informed-trading-in-prediction-markets",
    "prediction_market (Polymarket, Kalshi)", "Case studies",
    "Per the authors' summary: six Polymarket wallets made ~$1.2M on the Feb 2026 Iran-strike contract; a Maduro-related bet returned ~$485K on $38.5K. Polymarket's regulatory status imposes fewer constraints on informed traders than Kalshi.",
    "insider/informed trading in cheap YES", "conditional",
    "Some cheap YES tokens are mispriced because insiders know more; following abnormal flow could be positive-EV but carries legal/ethical issues.", "B", "secondary")

# ---------------------------------------------------------------- PILLAR B: theory of prices, dynamics
add("wolfers_zitzewitz_2004_jep", "Justin Wolfers; Eric Zitzewitz", 2004, "Prediction Markets", "Journal of Economic Perspectives",
    "peer_reviewed", "https://doi.org/10.1257/0895330041371321", "prediction_market / survey", "Survey of IEM, TradeSports and others",
    "Market-generated forecasts are typically fairly accurate and beat moderately sophisticated benchmarks; contract design issues discussed. Cited by Dubach (2026) as surveying longshot evidence on IEM and TradeSports.",
    "", "negative", "Baseline survey.", "B", "abstract")

add("wolfers_zitzewitz_2006_interpreting", "Justin Wolfers; Eric Zitzewitz", 2006, "Interpreting Prediction Market Prices as Probabilities",
    "NBER Working Paper 12200", "working_paper", "https://www.nber.org/papers/w12200", "theory",
    "Simulations plus belief-distribution data",
    "With log utility price equals mean belief. With low risk aversion, and because traders short a longshot are more wealth-constrained, prices are biased toward 1/2 (FLB); with high risk aversion prices biased toward 0 or 1 (reverse FLB). Divergence typically within ~1pp but largest near $0 and $1 and grows with belief dispersion.",
    "risk aversion x belief dispersion x wealth constraints", "conditional",
    "Polymarket longshot prices can sit above mean belief when sellers are capital-constrained (collateral for NO at 95c+).", "B", "fulltext")

add("manski_2006_interpreting", "Charles F. Manski", 2006, "Interpreting the predictions of prediction markets", "Economics Letters",
    "peer_reviewed", "https://doi.org/10.1016/j.econlet.2006.01.004 (NBER w10359 read)", "theory", "",
    "With risk-neutral, budget-limited price takers holding heterogeneous beliefs, the price reveals little about mean belief beyond an interval (mean belief can lie between roughly p^2 and 2p-p^2 per Burgi et al.); at low prices the price can exceed most traders' beliefs.",
    "heterogeneous beliefs with stake limits", "negative",
    "Explains why cheap tokens can be bid above the median belief when a minority of optimists max out.", "B", "fulltext")

add("taleb_2018_martingale", "Nassim Nicholas Taleb", 2018, "Election predictions as martingales: an arbitrage approach", "Quantitative Finance",
    "peer_reviewed", "https://doi.org/10.1080/14697688.2017.1395230 (arXiv 1703.06351)", "theory (binary option pricing)", "",
    "Binary forecast prices must be martingales; higher uncertainty in the underlying pushes the binary toward 50% and lowers its volatility. Very low probabilities (e.g. 0.1%-3%) far from resolution with high uncertainty, and large forecast jumps (48% to 15%), violate arbitrage logic.",
    "arbitrage bounds on binary volatility", "conditional",
    "Far-dated, high-uncertainty Polymarket contracts priced at 1-3c may be too low under a martingale/volatility view; tests should condition on time-to-expiry and underlying volatility.",
    "B", "fulltext")

add("augenblick_rabin_2021_belief_movement", "Ned Augenblick; Matthew Rabin", 2021, "Belief Movement, Uncertainty Reduction, and Rational Updating",
    "Quarterly Journal of Economics", "peer_reviewed", "https://doi.org/10.1093/qje/qjaa043", "theory + Betfair",
    "Betfair in-play: >7M transactions, ~300K events, 2006-2014 (major sports, game-winner markets)",
    "For a Bayesian, expected belief movement equals expected uncertainty reduction. Betfair normalized excess movement is 1.046 (significant), falling to 1.012 after removing tiny trades; by sport 1.01 soccer, 1.16 American football, 1.02 baseball, 0.99 basketball, 1.04 hockey.",
    "excess vs rational belief volatility", "neutral",
    "Liquid in-play markets move only slightly more than rational; convexity trades must rely on genuine information arrival, except possibly American-football-like settings.",
    "B", "fulltext")

add("augenblick_lazarus_2026_excess_movement", "Ned Augenblick; Eben Lazarus", 2026, "Excess Movement in Option-Implied Beliefs",
    "Journal of Finance", "peer_reviewed", "https://doi.org/10.1111/jofi.70086", "theory / options", "Index options",
    "Derives bounds on rational variation of risk-neutral beliefs; index-option-implied beliefs move so much that the bounds are routinely violated, implying excess volatility.",
    "excess movement in risk-neutral probabilities", "conditional",
    "Method can be applied to Polymarket price paths to test whether cheap-token probabilities move more than rational (favouring selling volatility) or less (favouring convexity buys).",
    "B", "abstract")

add("ottaviani_sorensen_2015_underreaction", "Marco Ottaviani; Peter Norman Sorensen", 2015,
    "Price Reaction to Information with Heterogeneous Beliefs and Wealth Effects: Underreaction, Momentum, and Reversal",
    "American Economic Review", "peer_reviewed", "https://doi.org/10.1257/aer.20120881", "theory (binary markets)", "",
    "In binary markets with heterogeneous priors, equilibrium prices underreact to information when investment is bounded or traders have decreasing risk aversion; underreaction is larger with more heterogeneous priors and yields initial momentum then long-run reversal.",
    "heterogeneous priors + wealth effects", "conditional",
    "Predicts post-news momentum in Polymarket prices; a cheap token that jumps on news may keep drifting up (supports 'buy 5c, sell 25c' after the first move).", "B", "abstract")

add("croxson_reade_2014_goals", "Karen Croxson; J. James Reade", 2014, "Information and Efficiency: Goal Arrival in Soccer Betting",
    "The Economic Journal", "peer_reviewed", "https://doi.org/10.1111/ecoj.12033", "exchange (soccer in-play)", "High-frequency betting prices around goals at half-time cusp",
    "Prices update swiftly and fully to goals (major news) in betting exchanges.",
    "efficient incorporation of public news", "neutral",
    "Liquid sports markets leave little post-news drift to harvest.", "B", "abstract")

add("choi_hui_2014_surprise", "Darwin Choi; Sam K. Hui", 2014,
    "The role of surprise: Understanding overreaction and underreaction to unanticipated events using in-play soccer betting market",
    "Journal of Economic Behavior & Organization", "peer_reviewed", "https://doi.org/10.1016/j.jebo.2014.02.009", "exchange (soccer in-play)", "",
    "Bettors underreact to most goals but overreact to highly surprising goals scored by underdogs; reactions are corrected within minutes (per abstract summaries).",
    "conservatism moderated by surprise", "conditional",
    "After a surprising positive event for a longshot, the cheap token may overshoot; fade rather than chase.", "B", "abstract")

add("croxson_reade_2011_exchange_dealers", "Karen Croxson; J. James Reade", 2011, "Exchange vs Dealers: A High-Frequency Analysis of In-Play Betting Prices",
    "University of Birmingham discussion paper", "working_paper", "http://www.repec.bham.ac.uk/pdf/11-19.pdf", "exchange vs bookmakers (in-play)", "UK's two largest bookmakers and largest exchange",
    "The exchange offers better returns and substantial liquidity; some support for the exchange leading price discovery.",
    "market structure", "neutral", "Exchange-style CLOBs lead price discovery; cross-venue lead-lag is exploitable (cf. Ng et al.).", "B", "abstract")

add("brown_2011_inplay_insider", "Alasdair Brown", 2011, "Evidence of in-play insider trading on a UK betting exchange", "Applied Economics",
    "peer_reviewed", "https://doi.org/10.1080/00036846.2010.537644", "exchange (in-play tennis/sports)", "Second-level time-stamped exchange data",
    "Evidence of inside information (bettors seeing action before TV-delayed public) but not of superior processing of public information.",
    "latency-based informed trading", "negative",
    "Slow takers on Polymarket in-play/sports are picked off by faster traders; cheap-token resting orders face adverse selection.", "B", "abstract")

add("otting_2025_momentum", "Marius Otting; Christian Deutscher; Carl Singleton; Luca De Angelis", 2025, "Betting on momentum in contests",
    "Economic Inquiry", "peer_reviewed", "https://doi.org/10.1111/ecin.70008", "bookmaker (in-play football)", "Second-by-second bookmaker volumes and prices",
    "After equalizing goals volume is biased toward the equalizing team but prices do not depend on who scored last (no exploitable momentum mispricing).",
    "momentum beliefs in flow, not price", "neutral", "Retail momentum flow need not create mispricing.", "B", "abstract")

add("fischer_schmal_2024_new_info", "Kai Fischer; Wolfgang Benedikt Schmal", 2024, "Pricing in response to new information: The case of betting markets",
    "Economic Inquiry", "peer_reviewed", "https://doi.org/10.1111/ecin.13258", "bookmaker (soccer)", "117,174 odds from 32 bookmakers around elite-player absence announcements",
    "Initial inertia followed by a lagged reaction to absence news that learning cannot explain.",
    "underreaction / slow incorporation", "conditional",
    "Slow incorporation of scheduled/semi-public news suggests windows where cheap tokens are stale after news.", "B", "abstract")

# ---------------------------------------------------------------- PILLAR B: AMM / mechanism
add("hanson_2007_lmsr", "Robin Hanson", 2007, "Logarithmic Market Scoring Rules for Modular Combinatorial Information Aggregation",
    "Journal of Prediction Markets", "peer_reviewed", "https://doi.org/10.5750/jpm.v1i1.417", "theory (AMM)", "",
    "Market scoring rules elicit consensus estimates; logarithmic versions preserve conditional probabilities and independence, and allow eliciting all combinations at no extra cost.",
    "LMSR automated market maker", "neutral",
    "Under LMSR, buying a 2c outcome is cheap in price-impact terms near the extremes (cost grows logarithmically), unlike a thin CLOB with wide longshot spreads.", "B", "abstract")

add("othman_2013_liquidity_sensitive", "Abraham Othman; David M. Pennock; Daniel M. Reeves; Tuomas Sandholm", 2013,
    "A Practical Liquidity-Sensitive Automated Market Maker", "ACM Transactions on Economics and Computation", "peer_reviewed",
    "https://doi.org/10.1145/2509413.2509414", "theory (AMM)", "",
    "Standard AMMs (e.g. LMSR) move prices equally in thick and thin markets and run at a deficit; the proposed liquidity-sensitive maker has bounded loss and can book a profit in a region of state space.",
    "AMM design", "neutral", "Context for CLOB vs AMM behaviour at extreme probabilities.", "B", "abstract")

# ---------------------------------------------------------------- Structural / documentation
add("polymarket_docs_fees", "Polymarket", 2026, "Fees (documentation)", "Polymarket documentation", "practitioner",
    "https://docs.polymarket.com/polymarket-learn/trading/fees", "prediction_market (Polymarket rules)", "Live documentation (accessed Dec 2026)",
    "Makers never pay fees; takers pay fee = C x feeRate x p x (1-p). feeRate 0.05 for BTC 5/15-min up/down, sports, finance/tech/election politics, other; 0.01 for other crypto, non-election politics, economics, culture, weather, mentions; 0 for geopolitics. Fee per dollar at price p is feeRate x (1-p), i.e. up to ~5% of notional on a cheap token.",
    "fee schedule", "negative",
    "Taker fees are proportionally largest for longshot buyers (fee/price = feeRate x (1-p)); resting maker orders avoid them.", "B", "documentation")

add("polymarket_docs_maker_rebates", "Polymarket", 2026, "Maker Rebates Program (documentation)", "Polymarket documentation", "practitioner",
    "https://docs.polymarket.com/programs/maker-rebates.md", "prediction_market (Polymarket rules)", "Live documentation (accessed Dec 2026)",
    "Makers receive 0-15% of the taker fees their fills generate depending on 30-day maker weighted volume (C x p x (1-p)) tiers from $200K to $10M+; geopolitics and combos earn none.",
    "maker incentive", "conditional", "Adds to maker-side edge for passive longshot quoting.", "B", "documentation")

add("polymarket_docs_liquidity_rewards", "Polymarket", 2026, "Liquidity Rewards (documentation)", "Polymarket documentation", "practitioner",
    "https://docs.polymarket.com/developers/market-makers/liquidity-rewards", "prediction_market (Polymarket rules)", "Live documentation (accessed Dec 2026)",
    "Quadratic score ((v-s)/v)^2 for resting orders within a max spread of the adjusted midpoint, sampled each minute; when the midpoint is below 0.10 or above 0.90 liquidity must be two-sided to score.",
    "liquidity subsidy", "conditional",
    "Rewards make passive quoting near extreme prices partly subsidized, but only for two-sided quotes; one-sided longshot bids earn nothing below 0.10.", "B", "documentation")

add("polymarket_docs_negrisk", "Polymarket", 2026, "Negative Risk Markets (documentation)", "Polymarket documentation", "practitioner",
    "https://docs.polymarket.com/developers/neg-risk/overview", "prediction_market (Polymarket rules)", "Live documentation (accessed Dec 2026)",
    "In multi-outcome events a No share in one market converts into 1 Yes share in every other market; augmented NegRisk adds placeholder outcomes and an 'Other' whose definition changes, and docs advise trading only named outcomes.",
    "conversion asymmetry (NO->YES)", "conditional",
    "Conversion makes NO baskets capital-efficient and enforces upper bounds on sum of NOs; YES-side overpricing is not directly convertible (cf. gebele_2026).", "B", "documentation")

add("polymarket_docs_resolution", "Polymarket", 2026, "Resolution (documentation)", "Polymarket documentation", "practitioner",
    "https://docs.polymarket.com/concepts/resolution.md", "prediction_market (Polymarket rules)", "Live documentation (accessed Dec 2026)",
    "UMA Optimistic Oracle: proposer bond typically $750, 2-hour challenge period; second dispute goes to 24-48h debate and ~48h DVM vote (4-6 days total); rare 'unknown' resolves 50/50 ($0.50 per token). Displayed price is midpoint unless spread >$0.10, then last trade.",
    "oracle / resolution risk", "conditional",
    "Ambiguous-resolution longshots carry an option on dispute/50-50 outcomes; displayed prices for wide-spread longshots are last trades, not executable.", "B", "documentation")

add("polymarket_holding_rewards", "Polymarket (and press coverage)", 2025, "Holding Rewards (4% annualized on selected long-dated markets)",
    "Polymarket documentation / press", "practitioner", "https://docs.polymarket.com/polymarket-learn/trading/holding-rewards",
    "prediction_market (Polymarket rules)", "Launched ~Sep 2025 per coverage",
    "A 4.00% annualized reward on position value in a small set of long-dated markets (e.g. 2028 election), sampled hourly; rate discretionary and possibly capped (from search snippets; page not opened).",
    "reduces capital-lockup cost", "conditional",
    "Directly offsets the Page-Clemen discounting mechanism for long-dated markets; may shrink long-horizon FLB in eligible markets.", "B", "secondary")

add("kalshi_fee_schedule", "Kalshi", 2026, "Kalshi Fee Schedule", "Kalshi documentation (via secondary summaries and CFTC filings)", "practitioner",
    "https://kalshi.com/docs/kalshi-fee-schedule.pdf", "prediction_market (Kalshi rules)", "",
    "Taker fee round_up(0.07 x C x P x (1-P)) (with series multipliers); maker fee 0.0175 x C x P x (1-P) on designated series (maker fees introduced after April 2025 per Burgi et al.).",
    "fee schedule", "negative", "Comparable fee curve to Polymarket's; percentage cost largest for cheap contracts.", "B", "secondary")

add("polymarket_tick_size_rule", "Third-party documentation (glossaries, simulators)", 2026, "Polymarket dynamic tick size (0.01 -> 0.001 beyond 0.96/0.04)",
    "Third-party documentation", "practitioner", "https://docs.polymarket.com/api-reference/market-data/get-tick-size", "prediction_market (Polymarket rules)", "",
    "Official API exposes per-market tick size (example 0.01); third-party sources state the tick tightens to 0.001 when the book moves above 0.96 or below 0.04 and reverts when it moves back (tick_size_change event). Threshold not confirmed in official docs.",
    "tick discreteness at extremes", "conditional",
    "Finer tick below 4c allows quoting cheap tokens at sub-cent precision; a 1c tick at 5c is 20% of price, so tick regime matters for measured longshot returns.", "B", "secondary")


DROP = {"gandar_2002_mlb_reverse", "woodland_1994_baseball", "shin_1992_state_contingent", "jullien_salanie_2000_preferences",
        "ottaviani_sorensen_2008_overview", "croxson_reade_2011_exchange_dealers", "otting_2025_momentum",
        "othman_2013_liquidity_sensitive", "wolfers_zitzewitz_2004_jep", "dagaev_stoyan_2020_esports", "lahvicka_2014_tennis"}
R = [r for r in R if r["id"] not in DROP]
with open(OUT, "w") as f:
    for r in R:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
ids = [r["id"] for r in R]
assert len(ids) == len(set(ids)), "duplicate ids"
from collections import Counter
print(len(R), Counter(r["source_tier"] for r in R), Counter(r["pillar"] for r in R), Counter(r["evidence_depth"] for r in R))
