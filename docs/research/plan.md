# Long-Shot Strategy — Project Scope & Research Plan

> **Document Status:** Draft v1.1 (Scope & Planning Phase)  
> **Location:** `docs/research/plan.md`  
> **Execution Status:** Research has **not** started. This document captures, expands, and organizes project specifications, methodology, isolation rules, and evaluation criteria for review and sign-off before Phase 1 begins.

---

## 1. Project Vision & Objectives

### 1.1 Intent
Build systematically upon existing academic research and publicly available empirical trading data to **theorize, design, and iteratively experiment on a novel long-shot trading strategy**—primarily targeting prediction markets (with Polymarket as the primary empirical laboratory), while drawing transferable insights from broader event-betting and asymmetric-payoff literature.

### 1.2 Core Objectives
1. **Map the theoretical landscape** of long-shot pricing, behavioral/structural mispricings (favorite-longshot bias and reverse favorite-longshot bias), prediction market microstructure, and convex position sizing.
2. **Empirically characterize and reverse-engineer** real-world, positive-expectancy long-shot traders and trade patterns from Polymarket's public data, prioritized by **account size** and **expectancy**.
3. **Synthesize structural edge hypotheses** identifying *where, when, and why* long-shot bets can carry positive expected value despite general market biases.
4. **Formulate and iteratively refine a novel strategy model** through exploratory experimentation aimed at discovering a robust, repeatable strategy design.

---

## 2. Strategic Philosophy & Adapted Risk Framework

This project intentionally targets a **high-risk, high-variance, positively skewed payoff profile**. Standard institutional quantitative gates and falsification frameworks are poorly suited to low-hit-rate, right-tail strategies and would prematurely discard viable asymmetric designs.

### 2.1 Exploration Over Falsification
- **Primary Orientation:** Exploratory design discovery rather than strict null-hypothesis falsification.
- **Role of Research:** Determine whether credible evidence of **positive expectancy potential** exists (even if localized to specific market regimes, categories, timing windows, price bands, or execution styles).
- **Role of Experimentation:** Once positive expectancy potential is supported by theoretical mechanisms and empirical evidence, experiments focus on **searching for, shaping, and hardening a robust strategy architecture**—rather than treating any single parameter failure or noisy drawdown as disproof of the overall concept.

### 2.2 Adapted Qualification & Risk Gates

| Dimension | Traditional Quant Strategy Gate | Adapted Long-Shot Exploratory Gate |
| :--- | :--- | :--- |
| **Win / Hit Rate** | Moderate to high (45%–70%+) | Explicitly low (e.g., 2%–25% for hold-to-expiry; higher for probability-expansion exits), offset by high payoff multiples (4x–50x+) |
| **Variance & Drawdowns** | Tight drawdown limits; penalizes volatility via raw Sharpe | Expects prolonged bleeding/flat periods punctuated by right-tail spikes; prioritize **expectancy, upside skewness, payoff-weighted edge, and bankroll survival** over raw Sharpe |
| **Statistical Significance** | Strict $t$-stat / $p$-value cutoffs before proceeding | Extreme right-skew makes naive $t$-tests underpowered; evaluate via **bootstrap/permutation CIs, Closing Line Value (CLV) / mark-to-market probability capture, calibration vs. implied odds, and mechanism repeatability** |
| **Passing / Advancement Bar** | Pass all gates simultaneously or reject | **Evidence of localized positive expectancy + plausible repeatable mechanism** is sufficient to advance into iterative model design |
| **Risk Precautions** | Minimize variance and tail losses per trade | **Ring-fenced risk capital & structural survival bounds** (position cap per event, correlation awareness, avoidance of unhedged blowup/ruin), while allowing full loss (100% of stake) on individual positions |

> **Important Discipline:** Relaxing traditional statistical/drawdown gates does **not** mean ignoring measurement traps. In Stage 2, rigorous filtering against survivorship bias, hidden hedging, market-making noise, and liquidity illusions is essential so that exploratory modeling builds on *genuine* positive expectancy rather than data artifacts.

---

## 3. Project Scope & Lifecycle

```mermaid
flowchart LR
    P0["Phase 0: Scope & Plan<br/>(Current)"] --> P1["Phase 1: Research Stage 1<br/>Academic Literature Review"]
    P1 --> P2["Phase 2: Research Stage 2<br/>Polymarket Reverse-Engineering"]
    P2 --> P3["Phase 3: Synthesis<br/>Expectancy Evidence & Archetypes"]
    P3 --> P4["Phase 4: Novel Model<br/>Strategy Theorization"]
    P4 --> P5["Phase 5: Exploration<br/>Iterative Experiments & Hardening"]
    P5 -. "Refine thesis & features" .-> P4
```

### In Scope
- Academic and practitioner literature across prediction markets, betting exchanges, event/outcome wagering, and adjacent asymmetric-payoff domains (e.g., deep OTM options / tail convexity, lottery anomalies).
- Public Polymarket datasets (Gamma/Data API, CLOB market/trade history, Polygon on-chain CTF Exchange / NegRisk / Conditional Token events, public profile/leaderboard data).
- Characterization frameworks for classifying long-shot trades and accounts, followed by quantitative and behavioral reverse-engineering of top candidates.
- Theoretical specification of a novel long-shot strategy model (edge hypothesis, selection rules, entry/exit logic, sizing/portfolio rules) and subsequent exploratory experimentation plan.

### Out of Scope (for Now)
- Live execution infrastructure, automated order routing, wallet key management, or production capital deployment (deferred until after exploratory experiments validate a candidate design).
- Non-public/private data sources or scraping restricted endpoints.
- General market-making, pure cross-exchange latency arbitrage, or favorite-grinding strategies (studied only insofar as they must be *separated* from genuine long-shot accounts during Stage 2).

---

## 4. Research Phase — Stage 1: Academic & Domain Literature Review

### 4.1 Objective
Establish a rigorous theoretical foundation explaining **why long-shots are mispriced**, **when long-shot buying has negative vs. positive expectancy**, and **how asymmetric binary bets should be structured and sized**.

### 4.2 Source Scope & Search Channels
Literature sourcing is **broad and multidisciplinary** (not limited to biomedical or single-index repositories) and explicitly covers:
- **Academic Indexes & Preprint Servers:** OpenAlex (multidisciplinary citation & working-paper index across economics, finance, statistics, and CS), **arXiv** (`q-fin`, `econ`, `stat`, `cs.GT`, `cs.LG`), **SSRN**, **NBER**, **RePEc**, and **Papers with Code**.
- **Peer-Reviewed Journals & Conferences:** Economics, finance, forecasting, and algorithmic game theory venues (e.g., *Journal of Prediction Markets*, *Management Science*, *Journal of Economic Perspectives*, *Journal of Finance*, *Quantitative Finance*, ACM EC, WINE, NeurIPS/ICML).
- **Credible Practitioner & Empirical Research:** Public quantitative analyses, prediction-market microstructure studies (Polymarket, Kalshi, PredictIt, Betfair, Manifold), and verifiable open-source notebooks—explicitly tagged by source tier (peer-reviewed vs. working paper/preprint vs. practitioner) in the literature matrix.

### 4.3 Core Research Pillars

#### Pillar A: Favorite-Longshot Bias (FLB) & Reverse FLB
- Classical empirical findings on FLB in pari-mutuel racing, fixed-odds betting, sports exchanges, and prediction markets (identifying when low-probability outcomes are systematically *overpriced*).
- **Reverse FLB & Underpriced Tails:** Conditions under which long-shots are *underpriced* (positive EV)—such as ambiguity aversion, thin/neglected markets, high-uncertainty early-stage events, cognitive anchoring/under-reaction to regime shifts, maker inventory skew, and specific market structures (e.g., categorical multi-outcome markets vs. binary markets).
- Behavioral & structural mechanisms: Prospect Theory probability weighting, risk-loving retail flow, informed vs. uninformed trader composition, transaction cost / spread asymmetry at extreme prices.

#### Pillar B: Prediction Market Microstructure & Pricing Dynamics
- CLOB vs. AMM pricing behavior at extreme probabilities ($p < 0.15$).
- Dynamics of binary event contracts: time-to-expiry decay, catalyst-driven jump risk, volatility/probability expansion prior to resolution, and information aggregation lag.
- Structural distortions in multi-outcome (NegRisk / categorical) markets, correlated event pairs, and fee/tick-size granularity effects near `0.01–0.10` (1¢–10¢).
- Recent empirical studies specifically examining Polymarket, Kalshi, PredictIt, Metaculus, Manifold, and Betfair calibration and trader profitability distributions.

#### Pillar C: Asymmetric Payoffs, Expectancy & Position Sizing
- Kelly criterion and fractional Kelly under **extreme payoff skewness** and **probability estimation error** (where small errors in $\hat{p}$ at $p = 0.05$ dramatically alter true EV and optimal stake).
- Portfolio construction across baskets of uncorrelated vs. correlated binary long-shots; geometric growth rate vs. ruin probability.
- Exit dynamics: mathematical trade-offs between **hold-to-resolution** and **convexity harvesting** (scaling out / taking profit on intermediate probability spikes, e.g., entering at $0.05$ and exiting at $0.25$–$0.40$).

#### Pillar D: Adjacent Asymmetric / Tail Domains (Selective Transfer)
- Deep out-of-the-money (OTM) options and tail-risk strategies (convexity, carry/bleed management, implied vs. realized tail distribution).
- Event-driven binary equity/credit catalysts (FDA approvals, M&A breaks, macro regime shocks).
- Sports exchange long-shot models (closing-line value, steam/line movement detection, liquidity-provider adverse selection).

### 4.4 Stage 1 Deliverables
1. **Annotated Literature Matrix:** Structured table of papers/studies (authors, year, domain, dataset, core finding on long-shots, identified mechanism, transferability to Polymarket).
2. **Taxonomy of Long-Shot Edge Mechanisms:** Explicit separation of *negative-EV traps* (what to avoid) vs. *candidate positive-EV regimes* (what to search for in Stage 2).
3. **Hypothesis & Feature Seed List:** Concrete, testable hypotheses and behavioral/market signatures to guide Stage 2's empirical reverse-engineering.

---

## 5. Research Phase — Stage 2: Polymarket Empirical Analysis & Reverse-Engineering

### 5.1 Objective
Analyze publicly available Polymarket market and wallet-level trade data to **identify, classify, prioritize, and reverse-engineer** accounts and trades exhibiting strong long-shot expectancy—especially at meaningful account scale.

### 5.2 Public Data Sources & Reconstruction Strategy
To avoid leaderboard distortion and incomplete PnL views, Stage 2 will map and combine public data layers:
- **Market & Event Metadata (Gamma / Data API):** Market IDs, questions, categories/tags, binary vs. NegRisk multi-outcome grouping, creation/start/end/resolution timestamps, resolution outcomes, total volume, liquidity metrics.
- **Trade & Orderbook Context (CLOB / Public Trade Feeds):** Execution prices, sizes, timestamps, buy/sell side, maker/taker attribution (where available), and pre/post-trade price trajectory (for mark-to-market / CLV analysis).
- **On-Chain Ground Truth (Polygon CTF / NegRisk CTF Exchange & Conditional Tokens):** Wallet-level fills, splits, merges, and redemptions—needed to reconstruct true realized PnL, detect multi-leg hedges across YES/NO or sibling outcomes, and resolve proxy-wallet structures accurately.
- **Public Leaderboards / Top Trader Lists:** Used strictly as a *supplementary discovery seed*, never as sole ground truth, due to survivorship bias and unadjusted strategy mixing.

### 5.3 Long-Shot Characterization & Classification Framework

Because raw low-price fills on Polymarket contain substantial non-directional noise, Stage 2 requires an explicit two-tier classification pipeline **before** ranking or reverse-engineering accounts.

#### Tier 1: Trade-Level Characterization
A trade/position is evaluated across multiple attributes rather than a single price cutoff:
1. **Entry Price Band (Provisional — to be calibrated empirically):**
   - *Ultra Long-Shot:* $0.005 \le p_{\text{entry}} \le 0.05$ (20x–200x gross payout)
   - *Core Long-Shot:* $0.05 < p_{\text{entry}} \le 0.15$ (6.7x–20x gross payout)
   - *Near Long-Shot:* $0.15 < p_{\text{entry}} \le 0.25$ (4x–6.7x gross payout)
   - *(Includes both buying cheap `YES` and buying cheap `NO`—treated symmetrically as low-implied-probability contracts.)*
2. **Resolution / Exit Mode Classification:**
   - **Hold-to-Resolution (Binary Payout):** Position held through event settlement.
   - **Probability-Expansion / Convexity Swing:** Bought at low probability and sold/reduced after a significant upward repricing (e.g., $0.06 \to 0.25$) without necessarily winning final resolution.
   - **Partial Scale-Out / Free-Roll:** Recoups initial stake on a price spike and leaves residual shares to ride to resolution.
3. **False-Positive / Non-Long-Shot Exclusion Filters:**
   - **Market-Making / Two-Sided Quoting:** Accounts continuously quoting both sides or capturing spread/liquidity rewards rather than taking directional tail risk.
   - **NegRisk / Multi-Outcome Bundle Arbitrage:** Accounts buying cheap legs as part of full-set minting/merging or sum-of-probabilities arbitrage across sibling markets.
   - **Hedge / Insurance Legs:** Small tail purchases paired against a dominant opposing exposure on the same event or tightly correlated market.
   - **Post-Outcome / Settlement-Delay / Oracle-Dispute Sniping:** Fills occurring after the real-world outcome is already publicly decided (or exploiting UMA dispute mechanics) rather than genuine ex-ante uncertainty.
   - **Dust / Zero-Intent Fills:** Trivial notional trades (e.g., $< \$10$) below meaningful deployment thresholds.

#### Tier 2: Account-Level Characterization
To separate **repeatable long-shot operators** from one-off lottery winners or generalists:
1. **Long-Shot Focus & Activity Thresholds:**
   - Minimum number of **independent events/markets** traded in long-shot bands (preventing single-event lucky hits from dominating rankings).
   - Meaningful share of capital deployed or PnL generated from classified long-shot positions (or clearly isolated long-shot sub-strategy within a larger sophisticated account).
2. **Survivorship & Luck Adjustment:**
   - Compare realized hit rate and ROI against market-implied baseline expectations ($E[\text{PnL}] = 0$ benchmark before fees/spread).
   - Measure **intermediate mark-to-market edge** (did their entries consistently move into profit / beat subsequent closing prices, even on bets that eventually lost?)—a critical high-signal metric when binary outcomes are noisy.
3. **Prioritization Matrix (Account Size $\times$ Expectancy):**
   Candidate accounts are scored and segmented across two primary axes:
   - **Axis 1 — Account Size / Scale:** Total capital deployed in long-shot trades, estimated bankroll / max concurrent exposure, realized dollar PnL, and liquidity footprint (signals capacity and seriousness).
   - **Axis 2 — Expectancy:** Realized EV per dollar risked (ROI on staked capital), payoff-weighted edge over entry-implied probability, consistency across time windows/events, and mark-to-market CLV.
   - *Priority Cohort:* Accounts scoring high on **both** size and expectancy first, followed by smaller high-expectancy specialists (which may reveal scalable niche edges that haven't hit capacity yet).

### 5.4 Reverse-Engineering Protocol (Deep-Dive on Top Candidates)
For prioritized long-shot accounts and trade clusters, extract structured behavioral and quantitative fingerprints:

1. **Market & Domain Selection:**
   - Category distribution (politics, geopolitics, macro, crypto, sports, culture, weather, niche events).
   - Structural preferences: Binary vs. NegRisk categorical markets, market liquidity/volume tier, market age at entry.
2. **Timing & Information Structure:**
   - Time-to-expiry at entry (long-dated vs. imminent catalyst vs. late-stage turnaround).
   - Entry relative to price action: contrarian (buying sharp dips / panic overreactions), momentum/news-reaction (first-mover on breaking catalysts), or quiet accumulation in illiquid/early markets.
   - Maker (passive limit orders capturing panic sells) vs. taker (aggressive sweeps) execution profile.
3. **Position Management & Exit Rules:**
   - Single-clip entry vs. laddered scaling / DCA across price drops.
   - Hold-to-expiry rate vs. active take-profit / free-rolling thresholds.
   - Capital lockup duration (capital velocity / annualized turnover).
4. **Portfolio & Sizing Geometry:**
   - Stake sizing relative to entry price (constant dollar risk vs. constant payout target vs. Kelly-like scaling).
   - Basket construction: spraying across multiple long-shots within a single multi-outcome event vs. concentrated high-conviction single-outcome bets.
   - Cross-event correlation and drawdown behavior across losing streaks.
5. **Archetype Synthesis:**
   - Cluster top reverse-engineered accounts into named, actionable **Strategy Archetypes** (e.g., *Early-Market Mispricing Specialists*, *News/Catalyst Tail Snipers*, *Passive Limit-Order Panic Harvesters*, *Convexity Swing Traders*, *Domain-Specialist Contrarians*, *NegRisk Tail-Skew Exploiters*), documenting each archetype's apparent edge source, capacity ceiling, and replicability.

### 5.5 Stage 2 Deliverables
1. **Data Pipeline & Methodology Spec:** Reproducible specification for data ingestion, wallet reconstruction, and exclusion filtering.
2. **Long-Shot Classification Rubric:** Final empirically calibrated definitions for trade-level and account-level classification.
3. **Prioritized Candidate Registry:** Ranked shortlist of Polymarket accounts segmented by Account Size and Expectancy, with summary metrics.
4. **Reverse-Engineering Dossiers & Archetype Catalog:** Deep-dive behavioral/quantitative breakdowns of top archetypes and specific illustrative trade lifecycles.

---

## 6. Downstream Roadmap (Post-Research Phases)

Once Stages 1 and 2 are complete, the project transitions through three structured follow-on phases:

### Phase 3: Cross-Stage & Cross-Run Synthesis
- Blindly compare outputs across independent hashed research folders in `research/` to evaluate convergence, independently replicated Polymarket archetypes, and unique methodological insights.
- Map empirical Polymarket archetypes (Stage 2) directly against academic mechanisms (Stage 1).
- Identify gaps or unexploited intersections where a **novel model** can improve upon or combine observed edges.
- **Advancement Check (Exploratory):** Confirm whether credible positive-expectancy pockets exist with identifiable, repeatable mechanics. If yes, select 1–3 high-potential thesis directions for modeling; if narrow or conditional, refine scope around the strongest pocket(s).

### Phase 4: Novel Model Theorization
Formalize one or more candidate strategy models with explicit components:
- **Edge Thesis:** Precise mechanism explaining why the target long-shots are mispriced and who is on the other side of the trade.
- **Universe & Screening Rules:** Eligible market structures, categories, liquidity floors, and price/time-to-expiry windows.
- **Signal / Fair-Value Engine:** How the model detects mispricing or catalyst convexity (structural/microstructure signals, cross-market implied probability inconsistencies, behavioral overreaction metrics, or domain-specific probability estimators).
- **Execution & Exit Blueprint:** Passive vs. active entry logic, partial take-profit / free-roll rules vs. hold-to-expiry rules.
- **Tail-Aware Sizing & Risk Architecture:** Fractional Kelly / bounded-risk sizing calibrated for probability estimation error, event-level loss caps, correlation grouping, and bankroll survival constraints.

### Phase 5: Iterative Exploratory Experimentation
- Historical replay / event-driven simulation on Polymarket historical trade & orderbook data (accounting for realistic spread, slippage, fill probability for passive orders, and capital lockup).
- Exploratory sweeps across entry bands, exit rules, market filters, and sizing schemes to map the robustness landscape (seeking broad, stable plateaus rather than single-point overfit optima).
- Monte Carlo bankroll path simulations under skewed payoffs to understand realistic losing-streak lengths, time-to-recovery, and survival bounds.
- Prospective paper-trading / shadow-tracking phase on live Polymarket markets to validate execution realism and out-of-sample expectancy before any real-capital considerations.

---

## 7. Key Risks, Methodological Pitfalls & Mitigations

| Pitfall | Why It Matters in Long-Shot Research | Mitigation in This Plan |
| :--- | :--- | :--- |
| **Survivorship & Lucky-Winner Bias** | In a pool of thousands of wallets buying 20x long-shots, dozens will look like geniuses purely by chance on 1–3 bets. | Require multi-event sample breadth, evaluate mark-to-market / CLV edge alongside realized PnL, and benchmark against implied-odds null distributions. |
| **Hidden Hedging & Multi-Wallet Splitting** | A wallet's public long-shot fills may be one leg of a cross-venue hedge, NegRisk bundle, or multi-wallet operation. | Use on-chain CTF splits/merges/sibling-outcome checks to flag hedged/arb behavior and treat single-leg appearances cautiously. |
| **Liquidity & Fill Mirage** | High theoretical ROI on 2¢ (`0.02`) contracts often collapses if orderbook depth only supports \$20 or passive orders never get filled. | Prioritize by **Account Size** alongside expectancy; analyze actual executed sizes and maker/taker dynamics. |
| **Post-Facto / Oracle Sniping Confusion** | Buying at 5¢ (`0.05`) right after news breaks or during UMA disputes looks like a "long-shot" in static snapshots but is actually latency/dispute arbitrage. | Check entry timestamps against price-jump inflection points, resolution timing, and dispute flags. |
| **Probability Estimation Fragility** | At $p = 0.05$, mistaking true probability $0.04$ for $0.06$ flips EV from $-20\%$ to $+20\%$. | Focus modeling on *structural/repeatable mispricing signals* and convex exit dynamics rather than fragile point-estimate forecasting alone. |

---

## 8. Workspace Organization & Multi-Agent Isolation Protocol

### 8.1 Repository Layout
The workspace (`.`) separates shared planning/specification documents from isolated, anonymous research executions:

```text

├── docs/
│   ├── research/
│   │   └── plan.md               # Master scope, methodology & isolation spec (read-only input to agents)
│   └── model/                    # Post-synthesis (Phase 3/4) consolidated model specifications
├── research/
│   └── <agent-hash-id>/          # One isolated, anonymous hashed directory per independent agent run
│       ├── README.md             # Anonymous run summary & output index
│       ├── stage1_literature/    # Annotated bibliography, mechanism taxonomy, hypothesis memo, papers
│       ├── stage2_polymarket/    # Data methodology, classification rubric, candidate registry, dossiers
│       ├── scripts/              # Self-contained ingestion, classification & reverse-engineering scripts
│       ├── data/                 # Run-local raw/processed datasets & caches
│       └── synthesis/            # Run-level cross-stage synthesis & candidate model theses
└── experiments/                  # Phase 5 exploratory backtests, sweeps & robustness logs (post-synthesis)
```

### 8.2 Multi-Agent Anonymity & Independence Rules
Multiple agents may independently execute the Research Phase (Stages 1 & 2) in parallel or sequentially. To ensure unbiased, comparable, and independently verifiable outputs:

1. **Hashed Containment:** Every research execution MUST write **all** of its artifacts—documents, methodology specs, scripts, notebooks, downloaded papers, and data caches—strictly inside its own unique, opaque hashed directory under `research/<hash>/` (e.g., an 8–12 character random or SHA-256 hex digest such as `7f3c91a4`).
2. **Strict Cross-Folder Blindness:** An executing agent MUST **NOT** list, inspect, read, import from, or reference any sibling directory inside `research/`. Each run treats `docs/research/plan.md` as its sole shared specification input.
3. **Anonymity Hygiene:** Folder names, filenames, scripts, and prose inside `research/<hash>/` MUST **NOT** contain identifying metadata (such as model name, provider, agent harness, or persona labels), enabling blind comparative evaluation across runs.
4. **Self-Contained Reproducibility:** Scripts and data pipelines inside a hashed folder should be self-contained relative to that folder (no cross-dependencies on other research runs), with dependencies and reproduction commands documented in that folder's `README.md`.
5. **Cross-Run Synthesis (Phase 3):** Only after independent runs conclude will a dedicated Phase 3 review compare hashed folders to identify convergent edge mechanisms, independently corroborated Polymarket archetypes, and high-value divergences before consolidating into `docs/model/`.

---

## 9. Open Calibration Decisions (For Review Before Phase 1)

Before kicking off Stage 1 and Stage 2, please review and confirm (or adjust) the following scoping defaults:

1. **Long-Shot Style Scope:** Should Stage 2 and subsequent modeling cover **both** *hold-to-resolution* bets and *convexity swing trades* (e.g., entering at $0.05$ and exiting at $0.25$ before resolution), or prioritize one over the other? *(Default in plan: cover both, classify them distinctly.)*
2. **Initial Price-Band Definition:** Are the provisional tiers (`<= 0.05` ultra, `0.05–0.15` core, `0.15–0.25` near-long-shot) aligned with your mental model of "long-shot", or do you want a tighter/wider ceiling (e.g., strictly `<= 0.10` or up to `<= 0.30`)?
3. **Target Capital Scale / Capacity:** When prioritizing Polymarket accounts by *account size*, do you have a rough target capital tier in mind (e.g., nimble `$1k–$50k` niche edges vs. `$100k+` institutional-capacity strategies)? *(Default in plan: prioritize large + high-expectancy accounts first, while preserving a secondary tier for high-expectancy smaller specialists.)*
4. **Event Category Focus:** Should Stage 2 scan **all** Polymarket categories initially to discover where positive expectancy concentrates empirically, or focus/exclude specific categories (e.g., sports, short-term crypto price brackets, politics)? *(Default in plan: broad empirical scan first, then narrow based on evidence.)*
5. **Model Execution Style (Downstream Intent):** Are you leaning toward a **systematic/quantitative** model (data/microstructure/rule-driven), a **semi-systematic / discretionary-assisted** model (human or LLM-assisted catalyst/probability judgment + systematic screening & sizing), or leaving that completely open until Research Stages 1 & 2 conclude? *(Default in plan: open until synthesis.)*
