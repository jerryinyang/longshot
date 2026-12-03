# Run-Level Cross-Stage Synthesis & Candidate Strategy Theses

> **Orientation (Section 2 Exploratory Philosophy):** Synthesize verified Stage 1 academic mechanisms (`32` literature entries, `31` API-verified) with remediated Stage 2 Polymarket empirical findings (`227` wallets: `140` round-robin `LEADERBOARD` + `87` outcome-agnostic `ORGANIC_FLOW`; `2,002` clean resolved long-shot positions across `1,413` canonical events) under strict statistical hygiene (symmetric filtering, `SETTLEMENT_CASHOUT` separation, `n_boot = 2,000` event-clustered CIs, and `L1O`/`L2O` sensitivity).

---

## 1. Exploratory Advancement Verdict: **CONDITIONAL ADVANCE (Narrow, Domain-Specific Pockets Only — Broad Heuristics Rejected)**

Remediating cohort survivorship conflation, asymmetric snipe filtering, and exit-mode endogeneity produces a **sharply more sober, realistic empirical picture** than naive pooled analysis:

1. **Outcome-Agnostic Baseline Confirms Severe FLB (`-37.0%`):** Across `1,120` clean resolved long-shot positions (`875` canonical events, `$303,030` staked) from **`87` non-leaderboard `ORGANIC_FLOW` wallets**, unselected long-shot buying loses **`-37.0%` ROI** (90% CI `[-70.3%, +13.5%]`, `L1O = -54.9%`, `L2O = -67.8%`; multi-event `ev >= 6` = **`-38.3%`**). **Every single market category is negative EV unconditionally in `ORGANIC_FLOW`** (`Crypto`: `-67.3%`, `Politics`: `-56.7%`, `Sports`: `-37.5%`, `Weather`: `-32.8%`, `Econ/Fin`: `-26.2%`, `Culture/Tech`: `-3.7%`).
2. **Leaderboard Survivorship Spread Exceeds +100pp (`+63.0%` vs `-37.0%`) — And Still Lacks Broad Statistical Significance:** PNL-seeded `LEADERBOARD` wallets (`882` positions, `589` events, `$2.73M` staked) show `+63.0%` overall ROI (`+65.1%` multi-event), yet even this survivor-selected pool has a 90% event-clustered CI crossing zero (`[-12.4%, +145.9%]` all-clean; `[-33.8%, +159.5%]` multi-event), and dropping just the top 2 canonical events flips multi-event leaderboard ROI to **`-19.9%`**.
3. **Where Genuine, Repeatable Localized Positive Expectancy Survives Rigorous Testing:**
   - **Quantitative Weather Ensemble Pricing (Strongest Multi-Event + Out-of-Leaderboard Replication):** `trader-08c288` (`48` canonical events, `+93.8%` ROI, **90% CI `[+18.4%, +158.1%]`**, `L1O = +66.1%`) is positive on *both* Hold-Equivalent selection (`+106.6%`) and true intermediate `CONVEXITY_SWING` (`+133.0%`). Crucially, an **independent non-leaderboard `ORGANIC_FLOW` wallet (`trader-f2109c`, `44` canonical weather events)** independently replicates the exact Weather specialist archetype (`+28.1%` overall, `L1O = +12.0%`, `+39.1%` across 45 Weather positions, `+115.2%` on true swings).
   - **Low-Attention Niche / Cultural Markets (`Culture/Tech`):** The sole `LEADERBOARD` category with a 90% CI strictly above zero (`+97.5%`, **90% CI `[+5.4%, +221.1%]`**, `L1O = +56.5%`, `L2O = +34.9%`, exemplified by non-truncated `trader-42b0a2` at `+501.9%`, CI `[+212.5%, +840.1%]`) and the least negative `ORGANIC_FLOW` category (`-3.7%`), aligning with Mancino et al. (2026) and Barberis (2013) on neglected/low-attention domains.
   - **Conditional Sports/Esports `NEAR`-Band Selection (Exploratory / High-Capacity Hypothesis):** While unselected `ORGANIC_FLOW` Sports loses `-37.5%` (refuting blind Sports buying), institutional scale concentrates in `NEAR`-band (`15¢–25¢`) single-match Sports/Esports (`trader-9af893`, `trader-e4cf6d`, `trader-1820c5`, plus organic 43-event specialist `trader-4eeb9f` at `+17.7%`). Advancing Sports into Phase 4/5 is justified **only** when anchored to an external sharp-odds fair-value model (Kaunitz, Zhong & Kreiner 2017), never as a blind category bet.

---

## 2. Stage 1 $\leftrightarrow$ Stage 2 Hypothesis Scorecard (`H1–H8`, Revised Strictly from Remediated Data)

| Hypothesis | Academic Anchor | Remediated Stage 2 Empirical Evidence | Honest Verdict |
| :--- | :--- | :--- | :---: |
| **H1:** Cheap `NO` beats cheap `YES` | Becker (2025/2026, *secondary practitioner*); Qiu & Qiu (2026) | Cheap `NO` (`<= 25¢`) is the **worst-performing side in BOTH cohorts**: **`-63.3%`** in `ORGANIC_FLOW` (CI `[-75.9%, -57.5%]`) and **`-44.7%`** in `LEADERBOARD` (`-57.5%` multi-event, CI `[-80.7%, -14.3%]`). | **Refuted** (Indiscriminate cheap `NO` loses heavily in both cohorts) |
| **H2:** Category-Conditional FLB Inversion | Cardozo & Rivero-Wildemauwe (2026); Le (2026); Mancino et al. (2026) | **Crypto is catastrophically negative in both cohorts** (`-67.3%` ORG, `-97.2%` LB). No category is unconditionally positive in `ORGANIC_FLOW` (Sports `-37.5%`, Weather `-32.8%`, Culture/Tech `-3.7%`). In `LEADERBOARD`, **Culture/Tech (`+97.5%`, CI `[+5.4%, +221.1%]`, `L2O = +34.9%`)** is robust, while Politics (`L1O = -0.9%`) and Sports (`L2O = -18.5%`) are outlier-sensitive. | **Partially Validated (Narrower than Hypothesized)** — Crypto trap confirmed; Sports requires active selection; Weather & Culture/Tech show cleanest niche edge |
| **H3:** True `CONVEXITY_SWING` Beats Hold-to-Expiry | Bondarenko (2014); Constantinides, Jackwerth & Savov (2013) | Once `SETTLEMENT_CASHOUT` (`exit >= 0.85`, `+585%` ROI, `100%` WR) and open swings are removed, **true `CONVEXITY_SWING` (`exit < 0.85`) is negative EV in aggregate** (`-8.9%` ORG, `-14.6%` LB, `-26.5%` multi-event LB). However, in `ORGANIC_FLOW` it cuts drag by **52pp** vs. `HOLD_EQUIVALENT` (`-8.9%` vs `-60.5%`, WR `46.1%` vs `9.9%`), and works powerfully *inside* Weather specialists (`trader-08c288` `+133.0%`, `trader-f2109c` `+115.2%`). | **Partially Validated (Drag Reducer, Not Standalone Edge)** — Fails without selection edge (`trader-614e61` `-58.7%`); enhances edge in Weather |
| **H4:** Ex-Ante Time-to-Expiry Regime Split | Page & Clemen (2013); Qiu & Qiu (2026) | Under exact ex-ante `endDate` and a **symmetric** `<1h` cutoff, the prior inverted-U **collapses**: `1h–24h` is `+72.5%` LB / `-34.2%` ORG; `7–30d` LB (`+170.9%`) flips to **`-29.2%` on `L1O`** (`-32.9%` ORG). Only **`> 30d` capital-lockup drag** holds across `LEADERBOARD` (`-47.8%`, `L1O = -70.9%`) and `ORGANIC_FLOW` `L1O` (`-68.1%`). | **Partially Validated (`>30d` Lockup Drag Only)** — Prior `<24h` / `7–30d` inverted-U was a filtering & outlier artifact |
| **H5:** Selective Multi-Outcome (NegRisk) Contender Picking | Cardozo & Rivero-Wildemauwe (2026); Gebele et al. (2026) | Both replicated Weather specialists buy `1–2` selective NegRisk bins/event (`trader-08c288`, `trader-f2109c`) rather than spraying dead tails, after cleanly excluding `1,424` NegRisk/SMC arb positions. | **Validated (Localized to Weather / Niche NegRisk)** |
| **H6:** Intermediate CLV / MFE Separates Skill from Luck | Kaunitz, Zhong & Kreiner (2017) | Archived CLOB `prices-history` covers only **`12.0%`** (`51/426`) of multi-event positive-EV positions and **`4.0%`** (`12/298`) of `Tier D` control positions (`1%–6%` for 24h CLV). | **Inconclusive / Untestable on Archived CLOB Data** (Requires live orderbook logging in Phase 5) |
| **H7:** Positive `sizing_beta` & Risk-Cap Discipline | Baker & McHale (2013); MacLean, Thorp & Ziemba (2011) | `100%` (`17/17`, median `+0.744`) of multi-event positive-EV wallets have `beta > 0`, **but `78.3%` (`36/46`, median `+0.396`) of `Tier D` losers and `90.9%` (`20/22`) of organic losers ALSO have `beta > 0`** (e.g., `trader-9c0f57` `+1.34`, `trader-bf9ca2` `+1.66`). | **Weakly Supported (Baseline Hygiene, Not Discriminator)** — Steeper slope among winners, but insufficient alone |
| **H8:** Passive Maker / Laddered Accumulation Beats Taker Sweeps | Dubach (2026); Bürgi, Deng & Whelan (2026) | Multi-hour laddering does **not** separate winners from losers (`26.7%` vs `26.3%`). Direct `/v2/trades?taker_only=true` shows a modest maker-share tilt (`36.0%` vs `23.6%` median USDC maker share), yet several winners are `0%` maker (`trader-9af893`, `0x7795`, `trader-42b0a2`) while huge losers are `77%–79%` maker (`trader-9c0f57`, `trader-bf647f`). | **Weakly Supported (Role Cost-Saver, Not Standalone Edge)** |

---

## 3. Revised Phase 4 / Phase 5 Candidate Strategy Theses (Strictly Grounded in Verified Evidence)

Because broad Polymarket heuristics (`blind Sports`, `blind Convexity Swing`, `blind cheap NO`, `blind passive laddering`) **all fail in outcome-agnostic flow**, Phase 4/5 modeling MUST anchor on **verifiable external fair-value engines** paired with tail-aware sizing and optional convexity management:

---

### Candidate Thesis 1 (Primary — Strongest Empirical Anchor): **Quantitative Weather Ensemble Model + Hybrid Exit Engine**
- **Empirical Basis:** The ONLY archetype with both a **statistically significant `LEADERBOARD` specialist** (`trader-08c288`, 48 events, `+93.8%`, CI `[+18.4%, +158.1%]`, `L1O = +66.1%`) AND an **independent `ORGANIC_FLOW` replication** (`trader-f2109c`, 44 events, `+28.1%`, `L1O = +12.0%`, `+39.1%` in Weather).
- **Edge Mechanism:** Public numerical weather ensembles (ECMWF IFS, GFS, HRRR, NBM) + real-time airport METAR/ASOS observations reprice daily maximum-temperature tail probabilities faster than retail Polymarket NegRisk temperature bins.
- **Universe & Screening:** NegRisk daily temperature markets (`0.07 <= p <= 0.22`; avoid `<5¢` dead-tail bins unless model exceedance probability exceeds `3x` market price), selecting `1–2` adjacent bins per city-date. Strictly exclude `> 30d` contracts.
- **Execution & Exit Blueprint:**
  - **Hybrid Limit + Selective Crossing:** Rest passive limit bids (`35%–55%` multi-hour laddering to avoid Dubach's spread tax) while allowing selective taker execution when ensemble updates create immediate `> +8pp` edge (matching `trader-08c288`'s `78.8%` maker fill count / `18.6%` maker USDC profile).
  - **Dual Profit Realization:** (1) Take intermediate `CONVEXITY_SWING` / `PARTIAL_FREE_ROLL` profits on `2.0x–3.5x` intraday forecast spikes (both `trader-08c288` `+133%` and `trader-f2109c` `+115%` profited on true swings); (2) Cash out already-decided winners at `>= 0.96` (`SETTLEMENT_CASHOUT`) for rapid daily capital turnover.
- **Sizing & Risk Architecture:** Baker-McHale shrunken fractional Kelly (`0.15x–0.20x` Kelly, `beta > 0` probability-scaled, capped at `<= 1.5%` bankroll per city-date and `<= 5%` per synoptic weather region).
- **Capacity Constraint (Explicit):** Low-Medium (`$5k–$30k` bankroll) due to shallow temperature orderbooks.

---

### Candidate Thesis 2 (High-Capacity Exploratory — External Fair-Value Required): **Sharp-Consensus Sports & Esports `NEAR`-Band Model**
- **Empirical Basis:** Unselected `ORGANIC_FLOW` Sports loses `-37.5%`, and `LEADERBOARD` Sports drops to `-18.5%` on `L2O` — proving **no unconditional Sports RFLB exists on Polymarket for naive buyers**. However, Sports supports `$50k–$500k+` institutional scale (`trader-9af893`, `trader-e4cf6d`, `trader-1820c5`, plus organic 43-event operator `trader-4eeb9f` at `+17.7%`), and Kaunitz, Zhong & Kreiner (2017) establish that sharp cross-book consensus odds beat slower/retail odds systematically.
- **Edge Mechanism:** Pure **cross-venue fair-value arbitrage (statistical, not riskless)**: compare devigged sharp sportsbook consensus (Pinnacle / Betfair Exchange) against Polymarket `NEAR`-band (`0.15 <= p <= 0.25`) single-match moneylines/spreads (Tennis, CS2/Dota 2 Esports, UFC, Cricket, Soccer).
- **Universe & Screening:** Strictly `0.15 <= p <= 0.25` (`NEAR` band only), `1h` to `7d` ex-ante pre-match window, minimum `$2,500` resting depth within `2¢`. **Strict ban on blind Sports entry without verified `+EV` over devigged sharp consensus (`p_sharp - p_poly >= +0.025`).**
- **Execution & Risk:** Passive maker bids posted ahead of line convergence (avoiding `trader-b0b484`'s `0%` maker `-38.1%` drag), `0.20x` shrunken Kelly, hard `<= 1.5%` single-match cap. Phase 5 MUST test whether Polymarket quotes actually lag sharp books enough after fees/spread to clear zero EV.

---

### Candidate Thesis 3 (Secondary Exploratory — Low-Attention Niche): **Neglected Cultural / Scheduled-Catalyst Mispricing Model**
- **Empirical Basis:** `Culture/Tech` is the sole `LEADERBOARD` category whose 90% bootstrap CI exceeds zero (`+97.5%`, CI `[+5.4%, +221.1%]`, `L1O = +56.5%`, `L2O = +34.9%`, `trader-42b0a2` `+501.9%` non-truncated) and the least negative `ORGANIC_FLOW` category (`-3.7%`), consistent with Mancino et al. (2026)'s finding that attention crowds into headline politics/crypto while niche markets stay under-analyzed.
- **Edge Mechanism:** Domain-specific quantitative forecasting in neglected non-crypto niches (broadcast voting/awards models, box-office/streaming trackers, structured tech/product release milestones) combined with strict avoidance of `Crypto` (`-67%` to `-97%`) and `> 30d` lockups (`-48%`).
- **Caveat:** Modest empirical sample (`66` LB / `59` ORG positions) and low-medium capacity (`$5k–$50k`) require prospective shadow-tracking before committing capital.

---

## 4. Mandatory Phase 5 Verification Priorities (Closing Open Data Gaps)

1. **Prospective Live Orderbook & Midpoint Snapshotter (Fixes H6 `4%–12%` CLV Blind Spot):** Because archived CLOB `prices-history` lacks trajectories for `88%–96%` of settled long-shot tokens, Phase 5 MUST record live orderbook bids/asks and midpoints every 5–15 minutes across Weather, Sports, and Culture/Tech markets to compute true **out-of-sample 1h/6h/24h CLV**, passive maker fill probability, and realistic spread slippage.
2. **External Fair-Value Backtest Harness (Weather Ensembles + Sharp Sports Odds):** Pair Polymarket historical/prospective snapshots directly with archived NOAA/ECMWF ensemble runs (Thesis 1) and Pinnacle/Betfair devigged closing lines (Thesis 2) to verify whether positive expectancy holds *ex-ante* without any leaderboard selection.
3. **Exit-Rule & Survival Stress Testing:** Sweep true pre-certainty `CONVEXITY_SWING` take-profit thresholds (`1.8x–4.0x`, `p_exit < 0.85`) against `HOLD_EQUIVALENT` (including `SETTLEMENT_CASHOUT` at `>= 0.96`) under 10,000-path skewed-payoff Monte Carlo simulations to confirm that `0.15x–0.20x` Kelly + `<= 1.5%` event caps bound 50%-drawdown risk below 5%.
