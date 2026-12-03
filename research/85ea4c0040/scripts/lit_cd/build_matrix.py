#!/usr/bin/env python3
"""Build pillar_CD_matrix.jsonl from curated records (all retrieved during this review)."""
import json, sys

OUT = sys.argv[1]
K = ["id","authors","year","title","venue","source_tier","url_or_doi","domain","dataset",
     "core_finding_longshots","mechanism","sign_for_longshot_buyer","transferability_to_polymarket",
     "pillar","evidence_depth"]

R = []
def add(*vals):
    assert len(vals) == len(K), (vals[0], len(vals))
    R.append(dict(zip(K, vals)))

# ---------------- PILLAR C: sizing, evaluation, exits, CLV ----------------
add("kelly_1956","Kelly, J. L. Jr.",1956,"A New Interpretation of Information Rate","Bell System Technical Journal","peer_reviewed",
    "https://doi.org/10.1002/j.1538-7305.1956.tb03809.x","sizing theory","n/a (theory)",
    "Origin of the log-optimal (growth-maximizing) betting fraction. Record verified via Crossref; content used here is as restated in Thorp (2006) and MacLean, Thorp & Ziemba (2010): for a binary bet the optimal fraction is edge divided by odds.",
    "Maximize expected log wealth per bet","n/a_method",
    "Applied to a YES share bought at price q with belief p: f* = (p - q)/(1 - q). Foundation for all sizing rules below.",
    "C","metadata_only")
add("thorp_2006_kelly","Thorp, E. O.",2006,"The Kelly Criterion in Blackjack, Sports Betting, and the Stock Market","Handbook of Asset and Liability Management, Vol. 1 (Elsevier), ch. 9","peer_reviewed",
    "https://doi.org/10.1016/s1872-0978(06)01009-x","sizing theory; blackjack; sports; equities","Author's betting/investing records; diffusion approximations",
    "Half Kelly keeps 3/4 of the full-Kelly growth rate while the chance of ever losing half the starting bankroll falls from 1/2 to 1/8; in general P(wealth ever falls to fraction x of start) = x^(2/c - 1) for fraction c of Kelly (continuous approximation). Betting 2x Kelly drives growth to ~zero; overestimating the edge by 2x while betting 1.5x Kelly leads to ruin. Overbetting is penalized far more than underbetting, so with uncertain edges one should assume the true edge is below the estimate.",
    "Concavity of log growth in bet size; asymmetric penalty for overbetting","n/a_method",
    "Directly supports fractional (1/4-1/2) Kelly for longshot contracts where p is estimated with large relative error. Diffusion formulas understate jump risk for binary payoffs, so treat them as optimistic.",
    "C","fulltext")
add("maclean_thorp_ziemba_2010","MacLean, L. C.; Thorp, E. O.; Ziemba, W. T.",2010,"Long-term capital growth: the good and bad properties of the Kelly and fractional Kelly capital growth criteria","Quantitative Finance 10(7):681-687","peer_reviewed",
    "https://doi.org/10.1080/14697688.2010.506108","sizing theory","Literature synthesis; simulation examples (read via 2010 working version 'Good and bad properties of the Kelly criterion')",
    "Kelly maximizes long-run growth and never risks total ruin, but bets can be very large and short-run risk high. Example: 700 bets each with a 14% edge, the least likely winning 19% of the time, can turn $1000 into $18 under full Kelly (while 16.6% of paths exceed $100,000); half Kelly can still end at $145. Errors in means matter ~20x more than errors in covariances (Chopra-Ziemba).",
    "Log utility; sensitivity to mean (edge) estimation error","n/a_method",
    "Long-shot strategies are exactly the regime of low win probability and high variance where full-Kelly paths are extremely dispersed; edge (mean) error is the dominant risk, so calibration of p matters more than anything else in sizing.",
    "C","fulltext")
add("baker_mchale_2013","Baker, R. D.; McHale, I. G.",2013,"Optimal Betting Under Parameter Uncertainty: Improving the Kelly Criterion","Decision Analysis 10(3)","peer_reviewed",
    "https://doi.org/10.1287/deca.2013.0271","sizing under estimation error; tennis betting","Simulation + tennis betting data",
    "When the win probability is estimated, plugging the estimate into Kelly gives worse out-of-sample growth than in-sample; bets should be shrunk, and shrunken-Kelly variants beat raw Kelly in simulation and on tennis data. Provides an approximate 'back of envelope' shrinkage factor (formula not seen; PDF was behind a bot wall).",
    "Estimation error in p; out-of-sample vs in-sample growth","n/a_method",
    "Core justification for shrinking Kelly stakes on Polymarket longshots where p is model-estimated; shrinkage should grow with the variance of the p estimate relative to the edge.",
    "C","abstract")
add("chu_wu_swartz_2018","Chu, D.; Wu, Y.; Swartz, T. B.",2018,"Modified Kelly criteria","Journal of Quantitative Analysis in Sports 14(1)","peer_reviewed",
    "https://doi.org/10.1515/jqas-2017-0122","sizing under estimation error; sports wagering","Decision-theoretic derivations",
    "Treating p as unknown yields decision-theoretic 'modified Kelly' fractions; resulting fractions differ markedly by loss function and, in the cases studied, are smaller than original Kelly.",
    "Uncertainty in p; loss-function-based estimators","n/a_method",
    "Confirms that any principled treatment of uncertainty in p reduces the stake; supports a below-Kelly default for longshots.",
    "C","abstract")
add("browne_whitt_1996","Browne, S.; Whitt, W.",1996,"Portfolio choice and the Bayesian Kelly criterion","Advances in Applied Probability 28(4)","peer_reviewed",
    "https://doi.org/10.2307/1428168","Bayesian sizing","Theory (random walk in random environment; beta prior)",
    "With unknown success probability and log utility, the optimal policy bets a fraction equal to a linear function of the posterior mean increment (Bayesian Kelly); beta-conjugate case analysed explicitly, including the cost of learning.",
    "Bayesian updating of p; posterior-mean Kelly","n/a_method",
    "For a single binary contract, log-optimal sizing depends on the posterior mean of p. The practical lever is therefore a good prior: shrink the model probability toward the market price before computing f*.",
    "C","abstract")
add("metel_2018","Metel, M. R.",2018,"Kelly Betting on Horse Races with Uncertainty in Probability Estimates","Decision Analysis 15(1)","peer_reviewed",
    "https://doi.org/10.1287/deca.2017.0359","multi-outcome Kelly under estimation error","Simulated horse-race data; multinomial logit probabilities",
    "Stochastic-optimization Kelly that accounts for multinomial-logit estimation error in outcome probabilities recovers return lost to estimation error relative to naive plug-in Kelly.",
    "Estimation uncertainty in mutually exclusive outcome probabilities","n/a_method",
    "Relevant to Polymarket multi-outcome events (elections with many candidates, 'which month' markets) where several longshot legs are mutually exclusive and their p's are jointly estimated.",
    "C","abstract")
add("busseti_ryu_boyd_2016","Busseti, E.; Ryu, E. K.; Boyd, S.",2016,"Risk-Constrained Kelly Gambling","Journal of Investing 25(3)","peer_reviewed",
    "https://doi.org/10.3905/joi.2016.25.3.118","drawdown-constrained sizing","Theory + numerical experiments",
    "If E[(r'b)^(-lambda)] <= 1 with lambda = log(beta)/log(alpha), then P(wealth ever falls below alpha) < beta; maximizing E log(r'b) under this constraint is convex (RCK). For two outcomes the RCK bet is a fractional Kelly bet; in multi-outcome examples RCK beats fractional Kelly at equal drawdown risk (e.g., growth 0.047 vs 0.035 at risk bound 0.1).",
    "Drawdown probability bound via exponential martingale","n/a_method",
    "Gives a tractable portfolio-level sizing rule for many simultaneous longshot positions with an explicit drawdown budget (e.g., alpha=0.5, beta=0.1).",
    "C","fulltext")
add("grossman_zhou_1993","Grossman, S. J.; Zhou, Z.",1993,"Optimal Investment Strategies for Controlling Drawdowns","Mathematical Finance 3(3)","peer_reviewed",
    "https://doi.org/10.1111/j.1467-9965.1993.tb00044.x","drawdown control","Theory",
    "Under a constraint that wealth never falls below a fraction alpha of its running maximum, the optimal CRRA policy invests in the risky asset in proportion to the surplus W_t - alpha*M_t.",
    "Stochastic floor at fraction of high-water mark","n/a_method",
    "Suggests scaling the longshot book by distance from a drawdown floor (cut risk after losing streaks, restore after new highs) rather than by total bankroll.",
    "C","abstract")
add("hsieh_barmish_2015","Hsieh, C.-H.; Barmish, B. R.",2015,"On Kelly betting: Some limitations","Allerton Conference on Communication, Control, and Computing","peer_reviewed",
    "https://doi.org/10.1109/allerton.2015.7447000","sizing theory critique","Worked examples",
    "Quantifies difficulties with Kelly when Taylor-style (mean-variance) approximations are used and when wealth drawdowns are considered.",
    "Approximation error; drawdown not controlled by log utility","n/a_method",
    "Mean-variance (Taylor) approximations to Kelly are poor for highly skewed binary payoffs; compute exact log-growth for longshots.",
    "C","abstract")
add("uhrin_sir_hubacek_2021","Uhrin, M.; Sir, G.; Hubacek, O.",2021,"Optimal sports betting strategies in practice: an experimental review","IMA Journal of Management Mathematics 32(4)","peer_reviewed",
    "https://doi.org/10.1093/imaman/dpaa029","sports betting sizing (horse racing, basketball, soccer)","Three large betting datasets; unified backtest protocol",
    "Plain Kelly and max-Sharpe proved infeasible with uncertain probabilities and often led to ruin; informal heuristics did worse (e.g., one heuristic ruined 85% of paths in horse racing). Tuned fractional Kelly was best or near-best across settings; drawdown-constrained Kelly performed similarly; a max-bet cap was inconclusive; distributionally robust Kelly was safest.",
    "Model probabilities noisier than assumed; fractional sizing absorbs error","n/a_method",
    "Strongest empirical support for a tuned fractional-Kelly default; tune the fraction on out-of-sample Polymarket longshot data rather than fixing it a priori.",
    "C","fulltext")
add("whitrow_2007","Whitrow, C.",2007,"Algorithms for Optimal Allocation of Bets on Many Simultaneous Events","Journal of the Royal Statistical Society Series C 56(5)","peer_reviewed",
    "https://doi.org/10.1111/j.1467-9876.2007.00594.x","simultaneous-bet Kelly","Real bookmaker odds (two examples)",
    "Develops stochastic-gradient algorithms for log-utility allocation across many simultaneous bets (generalized Kelly staking) and compares them with simplex methods.",
    "Joint log-growth optimization over concurrent bets","n/a_method",
    "A longshot book holding dozens of open contracts at once needs joint optimization; independent single-bet Kelly fractions over-commit total capital.",
    "C","abstract")
add("grant_johnstone_kwon_2008","Grant, A.; Johnstone, D.; Kwon, O. K.",2008,"Optimal Betting Strategies for Simultaneous Games","Decision Analysis 5(1)","peer_reviewed",
    "https://doi.org/10.1287/deca.1080.0106","simultaneous-bet Kelly; parlays","Theory",
    "With multiplicative parlay payouts, a Kelly or lambda-Kelly bettor gets the same monetary outcome by multibetting as by sequential single bets; a Kelly bettor should bet sequentially only when odds are expected to become more favorable closer to game time.",
    "Log-utility equivalence of parlays and sequential bets","n/a_method",
    "Timing rule: delay entry only if the price is expected to drift in your favor (e.g., predictable overreaction); otherwise enter when the edge is identified.",
    "C","abstract")
add("whelan_2024_mutually_exclusive","Whelan, K.",2024,"On optimal betting strategies with multiple mutually exclusive outcomes","Bulletin of Economic Research","peer_reviewed",
    "https://doi.org/10.1111/boer.12474","mutually exclusive outcome Kelly","Theory + illustrations",
    "For events with many possible winners, the jointly optimal strategy is more aggressive than outcome-by-outcome Kelly and can include negative-EV bets as hedges; but if odds include a margin and reflect probabilities correctly, the aggressive strategy loses more money and gives lower realized utility.",
    "Concave-utility optimization across exclusive outcomes","n/a_method",
    "Joint sizing of exclusive longshot legs (e.g., several candidates) is optimal only if the probability estimates are genuinely better than the market; otherwise it amplifies losses.",
    "C","abstract")
add("jacot_mochkovitch_2023","Jacot, B. P.; Mochkovitch, P. V.",2023,"Kelly criterion and fractional Kelly strategy for non-mutually exclusive bets","Journal of Quantitative Analysis in Sports 19(1)","peer_reviewed",
    "https://doi.org/10.1515/jqas-2020-0122","Kelly for overlapping bets","Theory (horse racing bet types)",
    "Extends Kelly to bets with no one-to-one map between bets and outcomes (e.g., win/place/show on the same race) and gives a new fractional-Kelly formulation for that case.",
    "Outcome-state formulation of overlapping payoffs","n/a_method",
    "Polymarket has overlapping contracts (e.g., 'X wins' and 'X wins by >N', nested date thresholds); size them on the joint outcome space.",
    "C","abstract")
add("beygelzimer_langford_pennock_2012","Beygelzimer, A.; Langford, J.; Pennock, D. M.",2012,"Learning Performance of Prediction Markets with Kelly Bettors","AAMAS 2012 (arXiv:1201.6655)","peer_reviewed",
    "https://arxiv.org/abs/1201.6655","prediction-market theory","Theory + simulation",
    "If all traders bet Kelly, the price equals the wealth-weighted average belief and the market learns like a Bayesian with bounded log regret to the best trader. Kelly stake for a YES share at price pm with belief p is (p - pm)/(1 - pm); lambda-fractional Kelly equals full Kelly using the revised belief lambda*p + (1 - lambda)*pm.",
    "Wealth reallocation toward accurate traders; fractional Kelly = belief shrinkage toward price","n/a_method",
    "Key design identity: choosing a Kelly fraction is the same as choosing how much to trust your model versus the Polymarket price. A 0.25 fraction means the model gets 25% weight.",
    "C","fulltext")
add("wolfers_zitzewitz_2006","Wolfers, J.; Zitzewitz, E.",2006,"Interpreting Prediction Market Prices as Probabilities","NBER Working Paper 12200","working_paper",
    "https://doi.org/10.3386/w12200","prediction-market theory","Theory + belief-distribution data",
    "With log utility, prices equal mean beliefs; for moderately dispersed beliefs prices are typically within about a percentage point of the mean belief. Lower risk aversion biases prices toward 0.5 (a favorite-longshot pattern); higher risk aversion biases prices toward 0 or 1 (a reverse favorite-longshot bias).",
    "Heterogeneous beliefs + risk preferences + wealth constraints","conditional",
    "The direction of longshot mispricing depends on who trades: risk-seeking or wealth-constrained crowds push longshots up (traps), while risk-averse crowds push them down (possible opportunities). Expect it to vary by Polymarket category.",
    "C","fulltext")
add("bailey_lopezdeprado_2014","Bailey, D. H.; Lopez de Prado, M.",2014,"The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality","Journal of Portfolio Management 40(5)","peer_reviewed",
    "https://doi.org/10.3905/jpm.2014.40.5.094","strategy evaluation","Theory + examples",
    "DSR is a probabilistic Sharpe ratio whose rejection threshold is raised to the expected maximum Sharpe across N independent trials; it adjusts for sample length, skewness and kurtosis, and for the variance of Sharpe ratios across trials.",
    "Multiple testing + non-normal returns inflate estimated Sharpe","n/a_method",
    "Longshot returns have extreme kurtosis (raw kurtosis ~15 at q=0.05), so the PSR/DSR denominator penalizes them heavily. Track the number of filter variants tried; a Sharpe ratio alone overstates skill.",
    "C","fulltext")
add("goetzmann_ingersoll_spiegel_2007","Goetzmann, W. N.; Ingersoll, J. E.; Spiegel, M. I.",2007,"Portfolio Performance Manipulation and Manipulation-proof Performance Measures","Review of Financial Studies 20(5)","peer_reviewed",
    "https://doi.org/10.1093/rfs/hhm025","strategy evaluation","Theory + simulation",
    "Popular performance measures (incl. Sharpe) can be gamed with derivatives even under high costs; the manipulation-proof measure resembles the average of a power utility over the return history.",
    "Option-like payoff shaping games moment-based metrics","n/a_method",
    "Evaluate longshot strategies with a utility or log-growth measure (MPPM-like, or realized Kelly growth), not with Sharpe ratio, which mis-ranks skewed payoffs.",
    "C","abstract")
add("taleb_2018_martingale","Taleb, N. N.",2018,"Election predictions as martingales: an arbitrage approach","Quantitative Finance 18(1)","peer_reviewed",
    "https://doi.org/10.1080/14697688.2017.1395230","binary-option pricing of forecasts","Theory; 2016 US election forecasts",
    "Treats a probability forecast as a binary option. Claims that higher uncertainty of the underlying pushes the binary price toward 0.5 and makes it less volatile, so extreme low probabilities (e.g., 0.1%-3% for Trump) and big swings (48% to 15%) violate arbitrage bounds.",
    "Martingale/arbitrage constraints on forecast paths","conditional",
    "If valid, very long-dated, high-uncertainty longshots should not trade near zero (supports buying them). But see clayton_2019: the 'pull to 0.5' heuristic is disputed, so do not treat it as a rule.",
    "C","fulltext")
add("clayton_2019","Clayton, A.",2019,"Election predictions are arbitrage-free: response to Taleb","Quantitative Finance 19","peer_reviewed",
    "https://doi.org/10.1080/14697688.2019.1639802","binary-option pricing of forecasts","Theory; counterexample",
    "Shows that, under mild assumptions, election forecasts are arbitrage-free; the 'standard result' that higher volatility pulls binaries to 50% is false in general (counterexample), and binary prices can be as volatile as 2016 forecasts without arbitrage.",
    "Bayesian martingale forecasts can be volatile","neutral",
    "Price volatility alone is not proof of mispricing. A longshot that swings a lot is not automatically underpriced.",
    "C","fulltext")
add("augenblick_rabin_2021","Augenblick, N.; Rabin, M.",2021,"Belief Movement, Uncertainty Reduction, and Rational Updating","Quarterly Journal of Economics 136(2)","peer_reviewed",
    "https://doi.org/10.1093/qje/qjaa043","belief-path rationality tests","Expert predictions; FanGraphs win probabilities; Betfair in-play sports (>7M transactions, ~300k events, 2006-2014)",
    "For a Bayesian, expected belief movement equals expected uncertainty reduction. Betfair in-play prices: normalized excess movement 1.046, falling to 1.012 after dropping tiny trades; by sport 1.01 (soccer), 1.16 (US football), 1.02 (baseball), 0.99 (basketball), 1.04 (hockey). Liquid sports-exchange prices are close to martingale on average.",
    "Excess movement = overreaction / noise trading","neutral",
    "A ready-made diagnostic for Polymarket price paths: compute normalized excess movement by category and price bucket. Values well above 1 suggest overreaction that a fade or take-profit rule could exploit; values near 1 mean early exits only change variance.",
    "C","fulltext")
add("page_clemen_2013","Page, L.; Clemen, R. T.",2013,"Do Prediction Markets Produce Well-Calibrated Probability Forecasts?","Economic Journal 123(568)","peer_reviewed",
    "https://doi.org/10.1111/j.1468-0297.2012.02561.x","prediction-market calibration vs horizon","Large prediction-market transaction dataset (Intrade era)",
    "Model and data show time to expiration produces a favorite-longshot bias (low-probability events overpriced). Markets are reasonably calibrated near expiry but significantly biased for distant events; after time value of money, the bias is exploitable only by traders with low discount rates.",
    "Capital lockup / time preference distorts long-dated prices","negative",
    "Long-dated Polymarket longshots are likely overpriced (buyer trap), and the mirror trade (buy the favorite) ties up capital. Prefer short-dated longshots, and apply a discount-rate hurdle to any long-dated entry.",
    "C","abstract")
add("richard_vecer_2021","Richard, M.; Vecer, J.",2021,"Efficiency Testing of Prediction Markets: Martingale Approach, Likelihood Ratio and Bayes Factor Analysis","Risks 9(2):31","peer_reviewed",
    "https://doi.org/10.3390/risks9020031","martingale tests; in-play betting","In-play EPL betting odds",
    "Tests whether the last quoted probability is the best predictor (martingale), including at stopping times when quotes hit bounds, and shows how a differing distributional view can be monetized by log-utility optimal trading.",
    "Martingale violations at price thresholds","conditional",
    "Template for testing whether Polymarket longshots that cross thresholds (e.g., spike from 5c to 20c) keep drifting or mean-revert, which decides whether a take-profit rule adds EV.",
    "C","abstract")
add("zervos_johnson_alazemi_2012","Zervos, M.; Johnson, T. C.; Alazemi, A.",2012,"Buy-low and sell-high investment strategies","Mathematical Finance 23(3)","peer_reviewed",
    "https://doi.org/10.1111/j.1467-9965.2011.00508.x","optimal stopping / round-trip trading","Theory (Ito diffusions with fixed costs)",
    "With fixed transaction costs, sequential buy-low/sell-high is never optimal for GBM-like processes (0 a natural boundary) but can be optimal for mean-reverting processes.",
    "Round-trip trading pays only under mean reversion, net of costs","conditional",
    "Take-profit/re-entry cycles on Polymarket longshots add value only if price paths mean-revert after spikes and the spread is small; under a martingale they just pay costs twice.",
    "C","abstract")
add("bennett_2024_cashout","Bennett, D.; Albertella, L.; Forbes, L.; et al.",2024,"People Place Larger Bets When Risky Choices Provide a Postbet Option to Cash Out","Psychological Science","peer_reviewed",
    "https://doi.org/10.1177/09567976241266516","cash-out behaviour","Behavioural experiments (details not retrieved)",
    "Title-level finding: offering a post-bet cash-out option leads people to place larger bets.",
    "Option to exit lowers perceived risk; encourages oversizing","n/a_method",
    "Process control: planning an early exit is not a reason to size above the hold-to-resolution Kelly stake.",
    "C","metadata_only")
add("kaunitz_zhong_kreiner_2017","Kaunitz, L.; Zhong, S.; Kreiner, J.",2017,"Beating the bookies with their own numbers - and how the online sports betting market is rigged","arXiv:1710.02824","working_paper",
    "https://arxiv.org/abs/1710.02824","soccer betting; consensus prices","10-year closing odds history; minute-level odds; 5 months of real-money bets",
    "Consensus closing odds are well calibrated (expected accuracy 45.9% vs realized 44.4% for the strategy's bets). Betting outlier bookmaker odds that deviate from consensus earned 3.5% (10-year sim) and 6.2% over 672 paper+real bets (8.5% on 265 real bets), until the bookmakers restricted the accounts.",
    "Consensus price as fair value; stale outlier quotes","positive",
    "Use the deepest or consensus price (Polymarket mid plus cross-venue quotes) as the fair-value prior and buy longshots only where one venue or the book lags. Expect capacity limits and fast decay.",
    "C","fulltext")
add("whelan_2026_clv","Whelan, K.",2026,"The Truth about Closing Line Value (blog post)","karlwhelan.com","practitioner",
    "https://www.karlwhelan.com/?p=2595","CLV as skill metric; NBA moneylines","3,670 NBA games 2022/23-2024/25, ~10 US sportsbooks",
    "Positive-CLV bets beat negative-CLV bets, but three of five positive-CLV deciles were unprofitable: the 9th decile averaged 5% CLV yet only +0.2% profit, and only the top decile was clearly profitable (~+11.4%). In college basketball, early bets on heavy underdogs reliably get CLV but still lose because the closing price contains a large margin.",
    "CLV must exceed the margin/overround embedded in the closing price","conditional",
    "Measure CLV against a de-vigged closing mid, and require CLV larger than spread plus fees. Longshot-side CLV is especially easy to obtain and especially misleading.",
    "C","fulltext")
add("moskowitz_2021","Moskowitz, T. J.",2021,"Asset Pricing and Sports Betting","Journal of Finance 76(6)","peer_reviewed",
    "https://doi.org/10.1111/jofi.13082","sports betting; momentum/value","100k+ contracts, NBA/NFL/MLB/NHL, ~3 decades (read via NBER conference draft)",
    "Momentum and value move betting prices from open to close and are fully reversed by the game outcome (delayed overreaction). Magnitudes are small (e.g., NBA open-to-close momentum ~60 bp/yr gross) and do not overcome transaction costs.",
    "Overreaction in line moves; small and cost-bounded","neutral",
    "Line moves can be partly overreaction, so 'beating the close' is not pure skill. Any momentum or fade signal on Polymarket must clear the spread; expect small effects.",
    "C","fulltext")
add("hubacek_sir_2022","Hubacek, O.; Sir, G.",2022,"Beating the market with a bad predictive model","International Journal of Forecasting 39(2)","peer_reviewed",
    "https://doi.org/10.1016/j.ijforecast.2022.02.001","model design vs market maker","Stock trading and sports betting settings",
    "Systematic profits are possible with a model that is worse than the market at prediction, if it is trained to be decorrelated from market prices and so exploits biases in the market maker's pricing.",
    "Decorrelation from price; taker advantage","positive",
    "A fair-value engine for longshots should target the residual (outcome minus price), using the price as a feature, rather than try to beat the market's Brier score outright.",
    "C","abstract")
add("rothschild_sethi_2016","Rothschild, D. M.; Sethi, R.",2016,"Trading Strategies and Market Microstructure: Evidence from a Prediction Market","Journal of Prediction Markets 10(1)","peer_reviewed",
    "https://doi.org/10.5750/jpm.v10i1.1179","prediction-market microstructure","Intrade 2012 presidential market; 6,300 trader accounts",
    "A diverse trader ecology runs from low-exposure arbitrageurs to large one-directional position holders. Most directional traders bet consistently in one direction. There is evidence suggestive of manipulation by a single large trader.",
    "Heterogeneous strategies; possible price manipulation","conditional",
    "Some longshot or favorite prices in political markets may reflect a single large trader rather than consensus belief. Check wallet concentration before treating a cheap longshot as mispriced.",
    "C","abstract")

# ---------------- PILLAR D: adjacent tail domains ----------------
add("boyer_vorkink_2014","Boyer, B. H.; Vorkink, K.",2014,"Stock Options as Lotteries","Journal of Finance 69(4)","peer_reviewed",
    "https://doi.org/10.1111/jofi.12152","equity options","US individual equity options",
    "Ex ante total skewness strongly negatively predicts option returns; return spreads between skewness-sorted option portfolios range from 10% to 50% per week, even after risk controls. Interpreted as compensation to intermediaries for unhedgeable risk when meeting demand for lottery-like options.",
    "Skewness preference + intermediary hedging cost","negative",
    "The most lottery-like contracts (cheapest, most skewed) should carry the largest premium. Cheap Polymarket longshots on retail-salient topics are the prime trap.",
    "D","abstract")
add("bollen_whaley_2004","Bollen, N. P. B.; Whaley, R. E.",2004,"Does Net Buying Pressure Affect the Shape of Implied Volatility Functions?","Journal of Finance 59(2)","peer_reviewed",
    "https://doi.org/10.1111/j.1540-6261.2004.00647.x","index and equity options","S&P 500 and stock options order flow",
    "Implied-volatility changes track net public buying pressure (index puts for SPX, calls for stocks); delta-neutral option-writing earns abnormal returns matching IV in excess of realized volatility.",
    "Demand pressure with limited arbitrage","negative",
    "Retail one-sided demand for YES longshots can lift prices above fair value when liquidity providers are capital constrained. Watch order-flow imbalance.",
    "D","abstract")
add("garleanu_pedersen_poteshman_2009","Garleanu, N.; Pedersen, L. H.; Poteshman, A. M.",2009,"Demand-Based Option Pricing","Review of Financial Studies 22(10)","peer_reviewed",
    "https://doi.org/10.1093/rfs/hhp005","options","Dealer/end-user position data",
    "Demand pressure raises an option's price in proportion to the variance of its unhedgeable part. End users are net long index options, especially OTM puts, which helps explain their expensiveness and the smirk.",
    "Unhedgeable inventory risk priced by dealers","negative",
    "Polymarket longshots cannot be hedged by market makers. Persistent net YES demand should carry a premium, and the premium shrinks when sell-side capital is abundant.",
    "D","abstract")
add("coval_shumway_2001","Coval, J. D.; Shumway, T.",2001,"Expected Option Returns","Journal of Finance 56(3)","peer_reviewed",
    "https://doi.org/10.1111/0022-1082.00352","index options","S&P 500 index options",
    "Zero-beta at-the-money straddles lose about 3% per week on average, suggesting priced systematic volatility risk beyond market beta.",
    "Volatility risk premium","negative",
    "Buyers of convex payoffs pay a premium on average. Prediction-market longshots tied to systematic/macro risk (crashes, recessions) may embed an insurance premium.",
    "D","abstract")
add("bakshi_kapadia_2003","Bakshi, G.; Kapadia, N.",2003,"Delta-Hedged Gains and the Negative Market Volatility Risk Premium","Review of Financial Studies 16(2)","peer_reviewed",
    "https://doi.org/10.1093/rfs/hhg002","index options","S&P 500 index options",
    "Delta-hedged long option positions underperform zero, by more in high-volatility periods, consistent with a negative market volatility risk premium; underperformance is smaller for options away from the money.",
    "Negative volatility risk premium","negative",
    "Long-volatility/long-convexity positions bleed on average. A longshot book is structurally long convexity and needs an explicit edge to overcome this.",
    "D","abstract")
add("bondarenko_2014","Bondarenko, O.",2014,"Why Are Put Options So Expensive?","Quarterly Journal of Finance 4(3)","peer_reviewed",
    "https://doi.org/10.1142/s2010139214500153","index puts","S&P 500 put options",
    "Historical S&P 500 put prices were too high relative to canonical models. A model-free test robust to peso problems and incorrect beliefs finds that no model in the studied class explains the put anomaly.",
    "Overpriced crash insurance","negative",
    "Disaster-type longshots (catastrophic market or geopolitical events) are likely overpriced. Buy them only with event-specific evidence.",
    "D","abstract")
add("byun_kim_2016","Byun, S.-J.; Kim, D.-H.",2016,"Gambling preference and individual equity option returns","Journal of Financial Economics 122(1)","peer_reviewed",
    "https://doi.org/10.1016/j.jfineco.2016.06.004","equity options","US equity options (summary via IDEAS abstract page)",
    "Calls on the most lottery-like stocks underperform calls on the least lottery-like stocks by roughly 10-20% per month. Overvaluation shows up in put-call parity deviations and is stronger in high-sentiment periods.",
    "Optimism-driven gambling preference","negative",
    "The longshot premium should be largest on hyped, attention-grabbing topics and in euphoric periods. Use sentiment and attention as conditioning variables to avoid.",
    "D","abstract")
add("bali_murray_2013","Bali, T. G.; Murray, S.",2013,"Does Risk-Neutral Skewness Predict the Cross-Section of Equity Option Portfolio Returns?","Journal of Financial and Quantitative Analysis 48(4)","peer_reviewed",
    "https://doi.org/10.1017/s0022109013000410","equity options","Delta- and vega-neutral skewness assets",
    "Strong negative relation between risk-neutral skewness and skewness-asset returns, consistent with positive skewness preference; not explained by standard factors.",
    "Skewness preference","negative",
    "More positively skewed claims earn lower returns. At the extreme low-price end of Polymarket, expect the worst average returns unless offset by specific information.",
    "D","abstract")
add("doran_jiang_peterson_2012","Doran, J. S.; Jiang, D.; Peterson, D. R.",2012,"Gambling Preference and the New Year Effect of Assets with Lottery Features","Review of Finance 16(3)","peer_reviewed",
    "https://doi.org/10.1093/rof/rfr006","equity options and lottery stocks","US options/stocks; Chinese stocks",
    "January OTM calls have the highest retail demand and are most expensive. Lottery-type stocks outperform in January but underperform in other months, and the Chinese analogue peaks in Chinese New Year month.",
    "Seasonal gambling demand","conditional",
    "Lottery demand is time-varying and seasonal. Polymarket longshot premia may swell around salient calendar events (big elections, finals) and when new retail flow arrives.",
    "D","abstract")
add("ilmanen_2012","Ilmanen, A.",2012,"Do Financial Markets Reward Buying or Selling Insurance and Lottery Tickets?","Financial Analysts Journal 68(5)","peer_reviewed",
    "https://doi.org/10.2469/faj.v68.n5.7","cross-asset tail strategies","Long-run multi-asset evidence (summary via EconPapers/IDEAS abstract)",
    "Selling volatility in either tail has earned long-run profits, while buying tail insurance or lottery-like assets has produced poor long-run returns. Insurance-selling gains look like rational premia, and lottery-selling gains look like investor irrationality or lottery-seeking/leverage-averse preferences. (A published comment by Taleb disputes the framing; Ilmanen's reply notes such selling suffers sharp losses in bad times.)",
    "Skewness pricing; lottery seeking; leverage aversion","negative",
    "Default prior: the longshot side is overpriced across asset classes. Edge must come from conditions that reverse that default.",
    "D","abstract")
add("ilmanen_thapar_tummala_2021","Ilmanen, A. S.; Thapar, A.; Tummala, H.",2021,"Tail Risk Hedging: Contrasting Put and Trend Strategies","Journal of Systematic Investing 1(1)","practitioner",
    "https://doi.org/10.52354/jsi.1.1.vi","tail hedging","Long-run index put and trend-following evidence",
    "Index puts are a costly tail hedge. The view that puts cost more but hedge better holds a kernel of truth, but on cost the evidence favors trend-following over buying puts.",
    "Persistent put premium; path-dependent hedging","negative",
    "Continuously holding cheap tail claims has a negative carry. Selective, signal-driven exposure beats a permanent longshot book.",
    "D","abstract")
add("israelov_2017","Israelov, R.",2017,"Pathetic Protection: The Elusive Benefits of Protective Puts","Journal of Alternative Investments 21(3)","practitioner",
    "https://doi.org/10.3905/jai.2018.1.066","tail hedging","Simulation; CBOE S&P 500 5% Put Protection Index",
    "Unless purchases and maturities are timed around drawdowns, protective puts offer little protection and can increase drawdowns and volatility per unit of expected return relative to simply holding less equity.",
    "Premium bleed + timing dependence","negative",
    "Timing matters: a longshot bought far from the catalyst decays (or locks capital) and may expire before the event window. Match contract horizon to the catalyst.",
    "D","abstract")
add("barberis_huang_2008","Barberis, N.; Huang, M.",2008,"Stocks as Lotteries: The Implications of Probability Weighting for Security Prices","American Economic Review 98(5)","peer_reviewed",
    "https://doi.org/10.1257/aer.98.5.2066","asset pricing theory","Theory (cumulative prospect theory)",
    "Under cumulative prospect theory probability weighting, a security's own skewness is priced: positively skewed securities can be overpriced and earn negative average excess returns (IPOs, distressed stocks, OTM options, etc.).",
    "Overweighting of small probabilities","negative",
    "Structural reason to expect overpriced low-probability YES shares. Reversal requires counter-forces (risk-averse liquidity, informed sellers absent, attention gaps).",
    "D","abstract")
add("bali_cakici_whitelaw_2011","Bali, T. G.; Cakici, N.; Whitelaw, R. F.",2011,"Maxing out: Stocks as lotteries and the cross-section of expected returns","Journal of Financial Economics 99(2)","peer_reviewed",
    "https://doi.org/10.1016/j.jfineco.2010.08.014","US equities (MAX effect)","CRSP stocks",
    "Stocks with the highest maximum daily return in the past month earn lower future returns; raw and risk-adjusted lowest-minus-highest MAX decile spreads exceed 1% per month, robust to standard controls; MAX subsumes the idiosyncratic-volatility puzzle.",
    "Lottery demand after salient jumps","negative",
    "A longshot that just spiked (salient recent jump) is likely to be overbought. Take-profit or avoid-entry after spikes, unless information-driven.",
    "D","abstract")
add("kumar_2009","Kumar, A.",2009,"Who Gambles in the Stock Market?","Journal of Finance 64(4)","peer_reviewed",
    "https://doi.org/10.1111/j.1540-6261.2009.01483.x","US equities / retail investors","Retail brokerage accounts + regional lottery data",
    "Individual investors prefer lottery-type stocks, more so in downturns and in regions with favorable lottery environments; lottery-type stocks underperform, hurting low-income investors who overweight them most.",
    "Gambling clientele demand","negative",
    "Longshot overpricing is a clientele effect. Markets dominated by casual or retail flow (pop culture, crypto price targets) should show the biggest longshot premium.",
    "D","abstract")
add("an_wang_wang_yu_2020","An, L.; Wang, H.; Wang, J.; Yu, J.",2020,"Lottery-Related Anomalies: The Role of Reference-Dependent Preferences","Management Science 66(1)","peer_reviewed",
    "https://doi.org/10.1287/mnsc.2018.3205","US equities","Five lottery measures; capital gains overhang",
    "Lottery anomalies are strong among stocks where investors are sitting on losses, but weak or even reversed among stocks where investors have gains; supports reference-dependent preferences.",
    "Gamble-to-break-even demand","conditional",
    "Longshot overpricing may depend on holder state. Markets where many traders are underwater (late in a losing narrative) may see 'get-back-to-even' YES buying. A conditioning variable worth testing.",
    "D","abstract")
add("mitchell_pulvino_2001","Mitchell, M.; Pulvino, T.",2001,"Characteristics of Risk and Return in Risk Arbitrage","Journal of Finance 56(6)","peer_reviewed",
    "https://doi.org/10.1111/0022-1082.00401","merger arbitrage (deal-break as longshot)","4,750 mergers 1963-1998",
    "Risk arbitrage (betting deals close, i.e., short the deal-break longshot) earns ~4% per year excess after costs, with returns resembling uncovered index put selling: uncorrelated in flat/rising markets, correlated in severe declines.",
    "Insurance premium for deal-break + crash correlation","negative",
    "Buying the break side of acquisition or regulatory-approval binaries pays on average only in crash states. On Polymarket, 'deal fails'/'approval denied' longshots are likely mildly overpriced except when correlated with broad stress.",
    "D","abstract")
add("baker_savasoglu_2002","Baker, M.; Savasoglu, S.",2002,"Limited Arbitrage in Mergers and Acquisitions","Journal of Financial Economics 64(1)","peer_reviewed",
    "https://doi.org/10.1016/s0304-405x(02)00072-7","merger arbitrage","US deals 1981-1996 (abstract of SSRN version)",
    "A diversified risk-arbitrage portfolio earns 0.6%-0.9% per month abnormal return, increasing in ex ante completion risk and target size, consistent with limited arbitrage capital.",
    "Limits to arbitrage on the completion side","negative",
    "Where liquidity providers are capital constrained and risk is lumpy, the low-probability 'failure' side is priced too high, a structural headwind for longshot buyers.",
    "D","abstract")
add("bester_martinez_rosu_2021","Bester, C. A.; Martinez, V. H.; Rosu, I.",2021,"Option Prices and the Probability of Success of Cash Mergers","Journal of Financial Econometrics 21(2)","peer_reviewed",
    "https://doi.org/10.1093/jjfinec/nbaa048","merger options","Option prices of cash-merger targets",
    "Option-implied merger success probabilities (MCMC state-space) predict deal outcomes beyond standard variables; the implied-volatility smile has a kink at the offer price proportional to success probability.",
    "Option-implied event probabilities are informative","neutral",
    "Cross-market implied probabilities (options, futures, sportsbooks) can serve as external fair values for Polymarket binaries on the same event.",
    "D","abstract")
add("gao_xing_zhang_2018","Gao, C.; Xing, Y.; Zhang, X.",2018,"Anticipating Uncertainty: Straddles around Earnings Announcements","Journal of Financial and Quantitative Analysis 53(6)","peer_reviewed",
    "https://doi.org/10.1017/s0022109018000285","event-day options","US equity straddles around earnings",
    "Individual-stock straddles usually lose, but ATM straddles held from 3 days before to the earnings date earn a highly significant +3.34%, especially for small, volatile, high-kurtosis, hard-to-trade firms, so investors underestimate event uncertainty.",
    "Underestimation of scheduled-event uncertainty","positive",
    "Scheduled, discrete catalysts with noisy signals are where tails can be underpriced. Buy longshots shortly before a known catalyst rather than holding them for weeks.",
    "D","abstract")
add("dubinsky_johannes_kaeck_2019","Dubinsky, A.; Johannes, M.; Kaeck, A.; Seeger, N. J.",2019,"Option Pricing of Earnings Announcement Risks","Review of Financial Studies 32(2)","peer_reviewed",
    "https://doi.org/10.1093/rfs/hhy060","event-day options","US equity options around earnings",
    "Option prices embed large, time-varying anticipated price uncertainty for earnings dates that predicts future realized volatility; separates event jump risk from daily diffusion.",
    "Event jump pricing","neutral",
    "Model scheduled-event jump risk separately from background drift when valuing Polymarket contracts that resolve after a known announcement.",
    "D","abstract")
add("kelly_pastor_veronesi_2016","Kelly, B.; Pastor, L.; Veronesi, P.",2016,"The Price of Political Uncertainty: Theory and Evidence from the Option Market","Journal of Finance 71(5) (retrieved as NBER WP 19812)","peer_reviewed",
    "https://doi.org/10.3386/w19812","event options (elections, summits)","International national elections and global summits",
    "Options whose lives span political events are more expensive, priced as protection against price, variance and tail risks, and more valuable in weak economies and under high political uncertainty.",
    "Event-risk premium","negative",
    "Tail claims on political events command a premium in financial markets. Polymarket political longshots may embed the same hedging demand from participants with outside exposure.",
    "D","abstract")
add("chen_gan_vasquez_2024","Chen, B.; Gan, Q.; Vasquez, A.",2024,"Does the Options Market Underreact to Firms' Left-Tail Risk?","Journal of Financial and Quantitative Analysis","peer_reviewed",
    "https://doi.org/10.1017/s0022109024000309","equity crash insurance","Bear spreads on US equities",
    "Firms' left-tail risk positively predicts crash-insurance (bear spread) returns: insurance on high left-tail-risk firms earns positive returns and on low-risk firms negative, explained by volatility underreaction and underreaction to tail-risk persistence.",
    "Underreaction to persistent tail risk","conditional",
    "Tails are underpriced where tail risk is persistent and observable but the market anchors on calm. Longshots on recurring-hazard events (repeat offenders, unstable situations) are a candidate pocket.",
    "D","abstract")
add("beckmeyer_branger_gayda_2023","Beckmeyer, H.; Branger, N.; Gayda, L.",2023,"Retail Traders Love 0DTE Options... But Should They?","SSRN Working Paper 4404704","working_paper",
    "https://doi.org/10.2139/ssrn.4404704","0DTE index options","Retail trades identified via price-improvement auctions",
    "More than 75% of retail S&P 500 option trades are 0DTE; despite lower effective spreads, retail investors incur substantial losses.",
    "Short-dated lottery demand; poor timing","negative",
    "Very short-dated, cheap convex bets attract retail flow and lose on average. Polymarket 'resolves today' longshots (intraday price targets) are a likely trap.",
    "D","abstract")
add("bryzgalova_pavlova_sikorskaya_2023","Bryzgalova, S.; Pavlova, A.; Sikorskaya, T.",2023,"Retail Trading in Options and the Rise of the Big Three Wholesalers","Journal of Finance 78(6)","peer_reviewed",
    "https://doi.org/10.1111/jofi.13285","retail options","Transaction-level data with wholesaler flags",
    "Retail options trading reached over 60% of volume. Retail traders prefer cheaper, weekly options with average bid-ask spreads of 12.6%, and lose money on average.",
    "Cheap-contract preference + wide spreads","negative",
    "Spread cost as a fraction of price explodes at low prices. A 1c spread on a 4c contract is 25%, so longshot edges must be measured net of the spread actually paid.",
    "D","abstract")
add("croxson_reade_2014","Croxson, K.; Reade, J. J.",2014,"Information and Efficiency: Goal Arrival in Soccer Betting","Economic Journal 124(575)","peer_reviewed",
    "https://doi.org/10.1111/ecoj.12033","in-play soccer exchange","High-frequency Betfair prices around goals near half-time",
    "Prices update swiftly and fully to goals (major news); no evidence of drift after clean news arrival.",
    "Fast incorporation of clean public news","neutral",
    "Polymarket longshots are unlikely to stay mispriced after clean, unambiguous public news. Edges must come from slower or ambiguous information.",
    "D","abstract")
add("choi_hui_2014","Choi, D.; Hui, S. K.",2014,"The role of surprise: Understanding overreaction and underreaction to unanticipated events using in-play soccer betting market","Journal of Economic Behavior & Organization 107","peer_reviewed",
    "https://doi.org/10.1016/j.jebo.2014.02.009","in-play soccer betting","In-play soccer odds (summary via IDEAS)",
    "Markets generally underreact to new events (conservatism) but overreact to highly surprising events, such as goals by underdogs.",
    "Surprise-dependent over/underreaction","conditional",
    "After a surprising event favoring a longshot, the spike may overshoot, which favors take-profit into the spike. This conflicts with angelini_deangelis_singleton_2022 (underreaction to late longshot goals), so test on Polymarket data.",
    "D","abstract")
add("angelini_deangelis_singleton_2022","Angelini, G.; De Angelis, L.; Singleton, C.",2022,"Informational efficiency and behaviour within in-play prediction markets","International Journal of Forecasting 38(1)","peer_reviewed",
    "https://doi.org/10.1016/j.ijforecast.2021.05.012","Betfair Exchange EPL match odds","Pre-match and in-play Betfair prices, EPL; out-of-sample 2019/20 season",
    "Reverse favourite-longshot bias on the exchange: home longshots with p <= 0.24 and away longshots with p <= 0.14 were underpriced (in-sample gross ROI 40% and 56%). Out of sample (2019/20) 175 bets at average odds 10.3 (implied 9.8%) won 17.7%, gross ROI 51.9% before commission. Markets underestimated late first goals by longshot teams, with mispricing strongest 20 seconds after the goal and still present at 5 minutes.",
    "Risk-averse exchange crowd -> favourite bias; surprise news underreaction","positive",
    "The best direct evidence that exchange longshots can be underpriced. Transfer is conditional: it needs a two- or three-outcome market with a risk-averse, sophisticated crowd. Small OOS sample (175 bets) means the CI is wide, so replicate on Polymarket sports before sizing.",
    "D","fulltext")
add("wheatcroft_2020","Wheatcroft, E.",2020,"Profiting from overreaction in soccer betting odds","Journal of Quantitative Analysis in Sports 16(3)","peer_reviewed",
    "https://doi.org/10.1515/jqas-2019-0009","soccer betting odds","20 leagues x 12 seasons",
    "Odds overreact to runs of favourable/unfavourable results. A Combined Odds Distribution statistic identifies teams whose odds over- or under-shoot, yielding a small but robust profit.",
    "Recency overreaction in odds","conditional",
    "After a run of narrative-driven moves (a candidate surging, a team streak), the out-of-favour side, which is often the longshot, can be underpriced. Fade-the-streak entries are a testable pocket.",
    "D","abstract")
add("smith_paton_vaughanwilliams_2006","Smith, M. A.; Paton, D.; Vaughan Williams, L.",2006,"Market Efficiency in Person-to-Person Betting","Economica 73(292)","peer_reviewed",
    "https://doi.org/10.1111/j.1468-0335.2006.00518.x","UK horse racing: exchanges vs bookmakers","Matched exchange and traditional odds",
    "Betting exchanges show significantly lower biases (including the favourite-longshot bias) than traditional bookmaker markets; an information-based model explains the FLB better than risk preferences.",
    "Lower costs + information structure","conditional",
    "Peer-to-peer markets like Polymarket should show a smaller longshot premium than bookmaker markets. Residual longshot mispricing is more about information than taste.",
    "D","abstract")
add("snowberg_wolfers_2010","Snowberg, E.; Wolfers, J.",2010,"Explaining the Favorite-Long Shot Bias: Is it Risk-Love or Misperceptions?","Journal of Political Economy 118(4)","peer_reviewed",
    "https://doi.org/10.1086/655844","US horse racing (win and exotic pools)","Large-scale racetrack data",
    "Tests using win and compound (exacta, quinella, trifecta) bets favour probability misperception over risk-love as the driver of the favourite-longshot bias (longshots overbet).",
    "Probability misperception","negative",
    "If misperception drives longshot overpricing, mispricing should be largest where outcomes are hardest to assess (many-outcome, low-information markets). Avoid those unless you have a superior model.",
    "D","abstract")
add("atanasov_2017","Atanasov, P.; Rescober, P.; Stone, E.; et al.",2017,"Distilling the Wisdom of Crowds: Prediction Markets vs. Prediction Polls","Management Science 63(3)","peer_reviewed",
    "https://doi.org/10.1287/mnsc.2015.2374","geopolitical forecasting","2,400+ participants, 261 events, two tournament seasons",
    "Market prices beat the simple mean of polls. Team prediction polls with temporal decay, performance weighting and recalibration beat markets, with the biggest advantage early in long-duration questions.",
    "Statistical aggregation + recalibration of skilled forecasters","conditional",
    "Skilled, recalibrated aggregates can beat market prices, mainly early in long questions. A fair-value engine should weight time-to-resolution and look for edges early.",
    "D","abstract")
add("mellers_2015","Mellers, B.; Stone, E.; Murray, T.; et al.",2015,"Identifying and Cultivating Superforecasters as a Method of Improving Probabilistic Predictions","Perspectives on Psychological Science 10(3)","peer_reviewed",
    "https://doi.org/10.1177/1745691615577794","geopolitical forecasting","IARPA forecasting tournaments",
    "Culling top performers into elite superforecaster teams was the winning strategy. Superforecasters kept high accuracy across hundreds of questions for two years, defying regression to the mean.",
    "Persistent individual skill","conditional",
    "Forecasting skill is persistent and identifiable, so a track-record-weighted ensemble (human or model) is a credible source of fair values. Its tail-specific advantage is not shown here.",
    "D","abstract")
add("baron_2014","Baron, J.; Mellers, B. A.; Tetlock, P. E.; et al.",2014,"Two Reasons to Make Aggregated Probability Forecasts More Extreme","Decision Analysis 11(2)","peer_reviewed",
    "https://doi.org/10.1287/deca.2014.0293","forecast aggregation","Theory + tournament data",
    "Averaged probabilities should be pushed toward 0 or 1, because (1) scale compression makes random error pull averages toward 0.5 and (2) individuals ignore the information held by others.",
    "Extremizing corrects under-confidence of averages","conditional",
    "Averaged model or crowd forecasts will overstate longshot probabilities unless extremized. Without extremizing, an averaged engine will 'find' spurious YES value on longshots.",
    "D","abstract")
add("lichtendahl_2017","Lichtendahl, K. C.; Grushka-Cockayne, Y.; Jose, V. R. R.; Winkler, R. L.",2017,"Bayesian Ensembles of Binary-Event Forecasts: When Is It Appropriate to Extremize or Anti-Extremize?","arXiv:1705.02391","working_paper",
    "https://arxiv.org/abs/1705.02391","forecast aggregation","Theory (Bayesian ensembles)",
    "Averaged forecasts are known to be under-confident, but optimal Bayesian aggregators sometimes extremize and sometimes anti-extremize, depending on the information structure of the experts.",
    "Shared vs private information determines extremizing","conditional",
    "Extremize only when forecasters (or model components) draw on independent information. Correlated LLM ensembles may not warrant it.",
    "D","abstract")
add("halawi_2024","Halawi, D.; Zhang, F.; Yueh-Han, C.; Steinhardt, J.",2024,"Approaching Human-Level Forecasting with Language Models","NeurIPS 2024 (arXiv:2402.18563)","peer_reviewed",
    "https://arxiv.org/abs/2402.18563","LLM forecasting vs crowds","Questions from Metaculus, GJOpen, INFER, Polymarket, Manifold",
    "A retrieval-augmented LM system scores Brier .179 vs crowd .149 overall (Polymarket subset .172 vs .127). It beats the crowd when the crowd is uncertain (0.3-0.7: .199 vs .246) but underperforms when the crowd is confident (e.g., below .05) because it rarely outputs low probabilities (hedging). The model+crowd average is best (.146).",
    "LLM hedging toward 0.5; complementarity with crowd","negative",
    "Critical caution: an LLM-based fair-value engine will systematically rate longshots as more likely than the market, generating false YES signals at exactly the prices of interest. Use LLMs only blended with price and extremized, never raw.",
    "D","fulltext")
add("schoenegger_2024","Schoenegger, P.; Tuminauskaite, I.; Park, P. S.; et al.",2024,"Wisdom of the silicon crowd: LLM ensemble prediction capabilities rival human crowd accuracy","Science Advances 10(45)","peer_reviewed",
    "https://doi.org/10.1126/sciadv.adp1528","LLM forecasting","12-LLM ensemble vs 925 human forecasters, 31 binary questions",
    "An ensemble of 12 LLMs outperformed a no-information benchmark and was statistically indistinguishable from the human crowd; LLMs showed acquiescence bias; exposure to the human median improved LLM accuracy by 17-28%.",
    "Ensembling; anchoring on human median","neutral",
    "LLM ensembles approach crowd accuracy only on small samples, and gain most when anchored on human or market consensus. This again argues for price-anchored blends.",
    "D","abstract")
add("karger_2025_forecastbench","Karger, E.; Bastani, H.; Yueh-Han, C.; Jacobs, Z.; Halawi, D.; Zhang, F.; Tetlock, P. E.",2025,"ForecastBench: A Dynamic Benchmark of AI Forecasting Capabilities","ICLR 2025 (arXiv:2409.19839)","peer_reviewed",
    "https://arxiv.org/abs/2409.19839","LLM vs expert forecasting","200 standard questions (market + dataset sources incl. 915 Polymarket questions in bank)",
    "Superforecaster median Brier 0.096 overall (0.074 on market questions) vs public 0.121 and best LLM 0.122. Including combination questions, superforecasters 0.076 vs best LLM 0.130. Experts beat the top LLM (p < 0.001).",
    "Human expert skill exceeds LLMs (as of 2024)","neutral",
    "As of the benchmark date, LLMs did not beat skilled humans or markets. A model-based edge on Polymarket longshots must be shown out of sample, not assumed.",
    "D","fulltext")
add("paleka_2026_pitfalls","Paleka, D.; Goel, S.; Geiping, J.; Tramer, F.",2026,"Pitfalls in Evaluating Language Model Forecasters","ICLR 2026 (arXiv:2506.00723)","peer_reviewed",
    "https://arxiv.org/abs/2506.00723","evaluation methodology","Analysis of prior LLM-forecasting evaluations",
    "Many forms of temporal leakage (logical leakage from resolved-question selection, misdated search results, retrieval models trained on future data) make backtested LLM forecasting results hard to trust, and evaluation performance may not extrapolate to real-world forecasting.",
    "Backtest leakage","n/a_method",
    "Any backtest of a model-driven longshot strategy on resolved Polymarket questions is vulnerable to leakage. Prefer live paper-trading or strictly pre-cutoff evaluation.",
    "D","abstract")
add("alur_2025_aia_forecaster","Alur, R.; Stadie, B. C.; Kang, D.; Chen, R.; et al.",2025,"AIA Forecaster: Technical Report","arXiv:2511.07678","practitioner",
    "https://arxiv.org/abs/2511.07678","LLM forecasting vs markets","ForecastBench + liquid prediction-market benchmark",
    "Reports superforecaster-level ForecastBench performance but underperforms market consensus on a liquid prediction-market benchmark. An ensemble with market consensus beats consensus alone. LLMs hedge toward 0.5 (e.g., true 0.85 reported as 0.6), so Platt scaling/extremization is essential. On a ForecastBench market subset, market price alone scores 0.096 Brier and the system with price 0.075.",
    "Hedging bias; additive information when blended with price","conditional",
    "Practical recipe: blend model probability with the Polymarket price and calibrate (Platt/extremize) before computing Kelly. Raw model probabilities will overstate longshots.",
    "D","fulltext")
add("turtel_2025_outcome_rl","Turtel, B.; Franklin, D.; Skotheim, K.; Hewitt, L.; Schoenegger, P.",2025,"Outcome-based Reinforcement Learning to Predict the Future","arXiv:2505.17989","working_paper",
    "https://arxiv.org/abs/2505.17989","LLM forecasting on Polymarket","1,265 held-out Polymarket questions",
    "An RL-finetuned 14B model reaches Brier 0.190 (ECE 0.062) vs Polymarket's own 0.151, so no model beat the market price. A one-share-per-question trading simulation still shows ROI over 10% (profit $52 vs $39 for a frontier baseline).",
    "Incremental information beyond price despite worse Brier","conditional",
    "A worse-than-market forecaster can still have positive trading value if errors are decorrelated (cf. hubacek_sir_2022), but simulated profits are vulnerable to leakage and ignore spreads.",
    "D","fulltext")

import re
KEEP_VOL = {"maclean_thorp_ziemba_2010","richard_vecer_2021","busseti_ryu_boyd_2016","garleanu_pedersen_poteshman_2009",
            "byun_kim_2016","ilmanen_2012","ilmanen_thapar_tummala_2021","barberis_huang_2008","croxson_reade_2014","choi_hui_2014"}
FIX = {
    "paleka_2026_pitfalls": {"authors": "Paleka, D.; Goel, S.; Geiping, J.; et al."},
    "turtel_2025_outcome_rl": {"authors": "Turtel, B.; Franklin, D.; Skotheim, K.; Hewitt, L.; et al."},
    "halawi_2024": {"venue": "arXiv:2402.18563", "source_tier": "working_paper"},
    "clayton_2019": {"venue": "Quantitative Finance"},
    "dubinsky_johannes_kaeck_2019": {"id": "dubinsky_johannes_kaeck_2018", "year": 2018, "authors": "Dubinsky, A.; Johannes, M.; Kaeck, A.; et al."},
    "doran_jiang_peterson_2012": {"id": "doran_jiang_peterson_2011", "year": 2011},
    "kelly_pastor_veronesi_2016": {"id": "kelly_pastor_veronesi_2014", "year": 2014, "venue": "NBER Working Paper 19812", "source_tier": "working_paper"},
    "lichtendahl_2017": {"authors": "Lichtendahl, K. C.; Grushka-Cockayne, Y.; Jose, V. R. R.; et al."},
    "page_clemen_2013": {"venue": "Economic Journal 123:491-513", "evidence_depth": "fulltext",
        "dataset": "Large Intrade/Tradesports-era transaction dataset, markets begun 2002-2007; political vs non-political splits",
        "core_finding_longshots": "S-shaped calibration curve with a longshot bias: overall a price of 0.20 corresponds to a 15.3% frequency (0.80 -> 87.4%); in political markets 0.20 -> 10.9%. The bias is stronger with more than 100 days to expiry; prices near 0 and 1 look roughly calibrated at the limit. Out-of-sample strategies (A: buy at 0.08-0.10 or above 0.61, sell otherwise; B: buy above 0.50) returned 5.25% and 9.55%, but a 15% (25%) discount rate cancels A (B).",
        "transferability_to_polymarket": "Long-dated Polymarket longshots around 0.10-0.30 are the classic overpriced zone (buyer trap), especially in politics. Short-dated contracts are better calibrated. Any long-dated trade must clear the trader's own cost of capital. (PDF stored as papers/page_clemen_2013_calibration.pdf.)"},
}
for r in R:
    if r["id"] not in KEEP_VOL:
        r["venue"] = re.sub(r"\s+\d+\(\d+\)(:\S+)?", "", r["venue"])
        r["venue"] = re.sub(r"(Choi|Bulletin)\b", r"\1", r["venue"])
    for k, v in FIX.get(r["id"], {}).items():
        r[k] = v

with open(OUT, "w") as f:
    for r in R:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(R), "records;", sum(r["pillar"]=="C" for r in R), "C;", sum(r["pillar"]=="D" for r in R), "D")
from collections import Counter
print(Counter(r["source_tier"] for r in R)); print(Counter(r["evidence_depth"] for r in R)); print(Counter(r["sign_for_longshot_buyer"] for r in R))
ids=[r["id"] for r in R]; assert len(ids)==len(set(ids))
