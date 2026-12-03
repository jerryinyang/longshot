# Phase 5: Exploratory Experimentation & Validation Blueprint

> **Document Status:** Phase 5 Experimental Design Blueprint  
> **Target Model:** Fair-Value-Gated Passive Tail Bidding (`FV-PTB`), specified in [phase4_model_specification.md](file://docs/model/phase4_model_specification.md).  
> **Orientation (`plan.md` §2):** Exploratory robustness mapping (seeking broad, stable positive-expectancy parameter plateaus and realistic survival bounds rather than point-overfit Sharpe optima), paired with strict empirical safeguards learned from Phase 3.

---

## 1. Mandatory Infrastructure Prerequisite: Live Orderbook & Midpoint Snapshotter

Both independent research runs hit the exact same historical data wall:
- Archived CLOB `prices-history` dropped `88%–96%` of settled long-shot tokens (`80a0013ffc`), making historical CLV/MFE testing impossible.
- Executed trade feeds lack resting orderbook depth and queue position (`85ea4c0040`), leaving passive fill probabilities and adverse-selection costs unobserved.

**Prerequisite Deliverable (`experiments/00_live_book_recorder/`):**
Before evaluating live execution realism for any sleeve, deploy a lightweight, read-only Polymarket CLOB orderbook & trade-tape recorder running continuously across target Weather, Crypto Barrier, and Sharp Sports markets:
- **Cadence:** Capture top-10 bid/ask depth levels, midpoint, spread, and recent prints every `5 minutes` (every `1–2 minutes` for Weather in the final `12h`).
- **Paired External Snapshots:** Timestamp-align Polymarket book snapshots with live external fair-value inputs (`NOAA/ECMWF/METAR` for Sleeve A; `Deribit IV + spot` for Sleeve B; `Pinnacle/Betfair` devigged odds for Sleeve C1).
- **Outputs:** Enables exact **queue-position-aware passive fill simulation**, **adverse-selection measurement** (comparing fill-conditioned vs. non-fill-conditioned outcomes), and true **1h / 6h / 24h out-of-sample CLV**.

---

## 2. Sequenced Experimental Suite (`E1–E4`)

### Experiment `E1`: Weather Ensemble Replay & Prospective Shadow Test *(Sleeve A — First Priority)*
- **Objective:** Validate the end-to-end `FV-PTB` core (joint NegRisk ladder pricing, log-odds shrinkage, joint mutually-exclusive Kelly, and fair-value-gated exit) on Polymarket's fastest-feedback domain (`100–300+` independent city-date events/month).
- **Design:**
  1. **Historical Replay:** Pair archived `GFS/ECMWF/NBM` forecast cycles + historical airport `METAR` records against all resolved Polymarket daily temperature ladders (`2025-06` to `2026-12`), simulating both passive fills (using historical fill-through at bid) and taker fills.
  2. **Prospective Shadow Run (`4–6 weeks`, `>= 150` city-date events):** Run live fair-value generation against the `00_live_book_recorder` snapshots to measure real queue fill rates, executable depth, and `1h/6h/24h` CLV.
  3. **Capacity Curve Test:** Simulate concurrent sleeve bankrolls of `$1k`, `$2.5k`, `$5k`, and `$10k` to map the exact ROI compression point (verifying where performance degrades toward `0x6a8d17`'s `5.5%` compressed regime).
- **Key Hypotheses Tested:**
  - Does EMOS + intraday METAR conditioning produce positive calibration edge (`Brier / log-score` better than Polymarket mid) out-of-sample?
  - Does **fair-value-gated overshoot exit** beat pure hold-to-resolution and blind `2×` take-profit on executable live bids?

---

### Experiment `E2`: Crypto Barrier All-Regime Volatility Replay *(Sleeve B — Highest Scalability Value)*
- **Objective:** Directly resolve `85ea4c0040`'s two critical fragility questions before advancing Sleeve B: (a) does a volatility-based touch/terminal model remain positive across **quiet months** (`2026Q1`), not just the Aug–Sep `2026Q3` spike? and (b) where does true net edge sit across `<= 5¢` vs. `5–10¢` vs. `10–25¢`?
- **Design:**
  1. **Full-Universe Barrier Replay:** Pull *all* resolved Polymarket binary crypto price-target contracts (`2025-06` to `2026-12`), explicitly parsing contract wording into `TOUCH` (*"reach / dip to"*) vs. `TERMINAL` (*"above / below on date"*), strictly excluding `crypto_updown`.
  2. **Fair-Value Calibration Sweep:** Benchmark three external vol engines against Polymarket executed trade prices:
     - *Model B1:* Options-implied volatility surface (`Deribit` ATM + wing skew) + Brownian reflection / barrier pricing.
     - *Model B2:* Realized HAR-RV / GARCH volatility + Student-$t$ fat-tail Monte Carlo first-passage simulation.
     - *Model B3:* Implied-realized blend with volatility-risk-premium haircut.
  3. **Decile & Regime Diagnostics:** Measure realized ROI, hit rate vs. entry price, and **weekly-clustered bootstrap CIs** across `p_model / p_mkt` deciles, separately for:
     - Quiet regime (`2026Q1`, low realized vol) vs. Volatile regime (`2026Q3`),
     - `TOUCH` vs. `TERMINAL` contracts,
     - Price bands (`2–5¢`, `5–10¢`, `10–15¢`, `15–25¢`).
  4. **Correlation & Cluster-Cap Stress Test:** Compare un-capped event Kelly against **weekly asset-factor caps (`3%`, `4%`, `6%`)** on realized drawdown depth during `2026Q1`.

---

### Experiment `E3`: Queue-Aware Passive Execution & Exit-Surface Robustness Sweep *(Shared Core)*
- **Objective:** Map broad parameter stability plateaus for the shared `FV-PTB` core using recorded live book snapshots (`E1` + `E2` shadow data).
- **Robustness Sweeps (Looking for Plateaus, Not Single-Point Optima):**
  - **Shrinkage Weight $w$:** `{0.15, 0.20, 0.25, 0.30, 0.35, 0.50}` + log-odds vs. linear pooling comparison.
  - **Execution Mode:** `100%` passive vs. `FV-PTB` hybrid (passive default + selective taker override at `Delta_take in {+3pp, +4pp, +6pp}`) vs. `100%` taker—explicitly quantifying **adverse selection on passive fills** (how much worse filled bids perform relative to unfilled bids!).
  - **Exit Policy Surface:** Pure Hold vs. `SETTLEMENT_CASHOUT (>= 0.96)` vs. Fair-Value-Gated Overshoot (`eps_exit in {+2pp, +3pp, +5pp}`) vs. mechanical `2×` benchmark.
  - **Kelly Fraction $\lambda$:** `{0.10, 0.15, 0.20, 0.25, 0.33}` under `10,000`-path **correlated skewed-payoff Monte Carlo simulations** (sampling weekly/regional clusters jointly, not i.i.d. bets).

---

### Experiment `E4`: Conditional Probes for Sleeve C1 (Sharp Sports) & Sleeve C2 (Pre-Deadline Capitulation)
Lightweight, time-boxed probes (`2–4 weeks` of live snapshot data) to decide whether either conditional sleeve merits full modeling:
- **Probe `E4a` (Sharp-Book Sports Moneylines):** Stream devigged Pinnacle/Betfair Exchange odds alongside Polymarket `15¢–25¢` binary moneylines across `>= 500` live matches (Tennis, Esports, UFC, Soccer). Measure frequency, duration, executable resting depth, and queue-adjusted EV of `p_sharp - p_poly >= +3pp` dislocations. **Kill if net lag after spread/queue fill is `< +1.5pp` or depth is `< $1k`.**
- **Probe `E4b` (Late-2026 Pre-Deadline Capitulation):** Shadow-track resting bids (`3¢–15¢`) placed strictly `6h–24h` **before** scheduled `endDate` on binary markets down `> 25%` in 24h (zero post-`end_date` fills). Test directly whether the post-April-2026 decay observed in `85ea4c0040`'s 5-wallet operator cluster is permanent bot crowding or still offers positive net expectancy.

---

## 3. Mandatory Measurement & Statistical Hygiene Standards (Carried From Phase 3)

Every Phase 5 simulation and shadow-tracking report MUST enforce these non-negotiable rules learned from auditing Runs `80a0013ffc` and `85ea4c0040`:

1. **Ex-Ante Clocks Only:** Always measure horizons against scheduled `endDate` (never realized `closedTime`). Apply any late-entry cutoff **100% symmetrically** to winners and losers.
2. **Native Volume Units & Stratum Honesty:** Filter liquidity using Gamma share volume and executable resting depth; report both equal-weighted and dollar-weighted (capacity-weighted) returns.
3. **Strict Exit-Mode Taxonomy:** Always separate `SETTLEMENT_CASHOUT (>= 0.85)` from true pre-certainty `CONVEXITY_SWING (< 0.85)`, and evaluate resolved and open positions symmetrically.
4. **Multi-Level Cluster Resampling:** Never bootstrap individual fills. Compute `>= 2,000`-draw bootstraps clustered by **both** `canonical_event_id` **and** **time/macro clusters** (settlement week for Crypto, calendar date/region for Weather).
5. **Outlier & Regime Stress Reporting:** Every experiment table MUST report:
   - Full-sample net ROI (after Polymarket's `r * p * (1 - p)` fee curve),
   - **Ex-top-3-events ROI** AND **Ex-top-3-weeks ROI**,
   - **Calibration metrics** (Brier skill score / log-loss improvement over Polymarket mid) and **live `1h / 6h / 24h` CLV** (high-signal diagnostics when binary resolution outcomes are noisy).

---

## 4. Exploratory Advancement Criteria (Phase 5 $\to$ Paper Trading / Live Pilot)

Honoring `plan.md` §2 (relaxed low-variance gates paired with hard structural survival discipline), a sleeve advances from Phase 5 exploratory replay/shadow testing to a ring-fenced micro-capital pilot if it satisfies:

| Criterion | Exploratory Passing Bar | Rationale |
| :--- | :--- | :--- |
| **Calibration / Fair-Value Skill** | Out-of-sample Brier / log-score strictly beats Polymarket midpoint across `>= 100` independent events (`>= 25` weeks for Crypto) | Proves external fair-value engine has real informational content independent of noisy binary realizations |
| **Positive Mark-to-Market / CLV Edge** | Positive mean live `6h/24h` CLV on filled entries (passive & hybrid), verifying fills are not net-toxic adverse selection | Guards directly against passive-order adverse selection ("filled only when wrong") |
| **Expectancy & Outlier Robustness** | Net realized ROI `> 0%` **and** positive **ex-top-3-events** (and non-catastrophic **ex-top-3-weeks**) net ROI after realistic fees & queue fill rates | Prevents advancing a single lucky month or 2-trade outlier |
| **Parameter Plateau Stability** | Positive net expectancy holds across a broad contiguous plateau of `(w, lambda, tau_maker)` rather than a single tuned point | Ensures robustness over backtest overfitting |
| **Monte Carlo Bankroll Survival** | Under `10,000` correlated-cluster Monte Carlo paths over `12 months`, probability of `>= 50%` ring-fenced bankroll drawdown `< 10%` (and ruin probability `< 1%`) | Operationalizes high-risk exploratory survival discipline without imposing artificial Sharpe cutoffs |
