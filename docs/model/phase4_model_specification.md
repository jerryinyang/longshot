# Phase 4: Novel Strategy Model Specification — Fair-Value-Gated Passive Tail Bidding (`FV-PTB`)

> **Document Status:** Unified Phase 4 Theoretical Model Specification  
> **Ground Truth:** Synthesized from remediated runs [`80a0013ffc`](file://research/80a0013ffc/README.md) and [`85ea4c0040`](file://research/85ea4c0040/README.md) via [phase3_cross_run_synthesis.md](file://docs/model/phase3_cross_run_synthesis.md).  
> **Scope Boundary:** Theoretical & algorithmic specification ready for Phase 5 historical replay, live shadow-tracking, and exploratory robustness sweeps. No live order routing or capital deployment is authorized until Phase 5 validation completes.

---

## 1. Core Architectural Thesis

**Fair-Value-Gated Passive Tail Bidding (`FV-PTB`)** separates **what makes a long-shot mispriced** (domain-specific external fair-value engines) from **how tail contracts must be filtered, executed, exited, and sized** (a single shared quantitative core).

```mermaid
flowchart TD
    U["Polymarket Live / Historical Universe"] --> G1["Layer 1: Structural & Microstructure Gate<br/>(Binary or Joint NegRisk | 6h-30d | 5c-25c | Depth & Vol)"]
    G1 --> FV["Layer 2: External Fair-Value Engine<br/>(Sleeve A: Weather | Sleeve B: Crypto Barrier | Sleeve C: Sharp Sports / Pre-Deadline)"]
    FV --> SH["Layer 3: Bayesian Log-Odds Shrinkage<br/>(Anchor model p_hat toward market p_mkt; weight w in 0.20-0.35)"]
    SH --> EX["Layer 4: Passive-First Execution Gate<br/>(Default resting bid; cross ask ONLY if net edge >= tau_take)"]
    EX --> SZ["Layer 5: Shrunken Fractional Kelly + 3-Tier Risk Caps<br/>(Per-Position | Per-Event/Ladder | Correlated Factor Cluster)"]
    SZ --> PM["Layer 6: Fair-Value-Gated Exit & 96c Capital Recycling<br/>(Hold by default; exit if bid > p_shrunk + eps OR bid >= 0.96)"]
```

### Why This Design Is Structurally Novel Relative to Observed Polymarket Operators
1. **Eliminates Taker Drag & Adverse Drift:** Defaulting to passive resting bids captures the `5–53pp` maker–taker spread advantage documented across every long-shot band and eliminates the `-7.5%` to `-23.6%` 24-hour post-taker adverse drift.
2. **Eliminates Flipper Inventory Bleed:** Unlike passive penny-tick flippers (`A4`) who quote blindly and lose `-95%` to `-100%` on unsold inventory, `FV-PTB` posts bids **only** where an external fair-value model certifies positive hold-to-resolution expectancy—so un-flipped inventory remains a positive-EV asset.
3. **Eliminates Premature Winner Exits & Mechanical Take-Profit Traps:** Replaces debunked `2×` mechanical take-profits with continuous fair-value comparison, capturing intraday overshoots without forfeiting right-tail payoff convexity (`0xab51c5` leaked `$101k` selling winners early), while still harvesting `>= 96¢` `SETTLEMENT_CASHOUT` liquidity for fast capital velocity.
4. **Controls Tail Estimation Error & Hidden Correlation:** Explicitly shrinks model probabilities toward market prices (Baker & McHale 2013) and enforces **correlated-factor cluster caps** (same-week crypto assets, same synoptic weather system) rather than naive per-event caps.

---

## 2. Shared Core Engine Specification (Applies to All Sleeves)

### 2.1 Layer 1 — Structural Universe & Eligibility Gate
A candidate contract $i$ in parent event $e$ passes Layer 1 if and only if:
1. **Market Structure:**
   - **Binary markets:** Allowed by default.
   - **NegRisk multi-outcome ladders:** **Strictly prohibited** as isolated single-leg bets; permitted **only** when the sleeve's fair-value engine prices the entire mutually-exclusive partition $\{1, \dots, K\}$ jointly ($\sum_{k=1}^K \hat{p}_k = 1$).
2. **Ex-Ante Time Horizon:**
   - Measured strictly against **scheduled `endDate`** ($T_{\text{sched}}$), never realized close time:
     $$t_{\min} \le T_{\text{sched}} - t \le 30\text{ days}$$
   - Default $t_{\min} = 6\text{ hours}$ (avoids toxic `< 6h` taker flow and post-outcome/oracle-dispute contamination).
   - *Sleeve A (Weather) Override:* $t_{\min} = 1\text{ hour}$ strictly prior to daily station measurement lock, as intraday METAR observations drive peak informational advantage inside the final `24h`.
3. **Entry Price Band:**
   - **Primary Operating Band:** $0.05 \le p_{\text{entry}} \le 0.25$ (`CORE` + `NEAR`, where binary weighted returns are defensible and variance/calibration error are manageable).
   - **Hard Floor:** $p_{\text{entry}} < 0.02$ is **banned** for directional holds (observed hit rate `0%–1.3%`).
   - **Restricted Ultra Band ($0.02 \le p_{\text{entry}} < 0.05$):** Permitted **only** when the unshrunk fair-value ratio clears an extreme conviction hurdle ($\hat{p}_{\text{model}} / p_{\text{entry}} \ge 2.5$) AND position cap is halved (`0.5×` standard cap).
4. **Liquidity & Tradability Floor:**
   - Cumulative market share volume $\ge 10{,}000$ shares (`Gamma` native unit, avoiding thin-market `-41%` to `-66%` traps).
   - Resting orderbook depth within `2¢` of mid $\ge D_{\min}$ (sleeve-specific: `$250` for Sleeve A Weather; `$1,500` for Sleeve B Crypto; `$2,500` for Sleeve C1 Sports).
   - Excluded outright: recurring `crypto_updown` (`5m/15m/1h/daily`), narrative Politics/Elections/Geopolitics, and active UMA dispute markets.

### 2.2 Layer 2 & 3 — External Fair Value & Bayesian Shrinkage
Because at $p = 0.05$ a `±0.01` estimation error flips EV by `±20%`, raw external model probabilities $\hat{p}_{\text{model}}$ are **never** fed directly into execution or Kelly sizing.

Let $p_{\text{mkt}}$ be the current executable midpoint (or conservative offer/bid reference) on Polymarket, and $\hat{p}_{\text{model}} \in (0, 1)$ be the sleeve's external fair-value probability. Compute the **log-odds shrunken probability** (preserving valid tail scaling near `0` and `1`):

$$\text{logit}(\hat{p}_{\text{shrunk}}) = w \cdot \text{logit}(\hat{p}_{\text{model}}) + (1 - w) \cdot \text{logit}(p_{\text{mkt}})$$

$$\hat{p}_{\text{shrunk}} = \frac{1}{1 + \exp\!\bigl(-\text{logit}(\hat{p}_{\text{shrunk}})\bigr)}$$

- **Shrinkage Weight $w \in [0.20, 0.35]$:** Calibrated per sleeve in Phase 5 via out-of-sample Brier/log-score optimization (lower $w \approx 0.20$ when market volume is high or model uncertainty is wide; higher $w \approx 0.35$ for direct physical/observable-state models like intraday weather).
- *Note:* Phase 5 will benchmark log-odds pooling against linear pooling $\hat{p}_{\text{lin}} = w \hat{p}_{\text{model}} + (1 - w) p_{\text{mkt}}$ (log-odds is preferred theoretically for extreme tails because linear pooling over-weights rare-event models at `p = 0.03`).

### 2.3 Layer 4 — Fee-Adjusted Edge & Passive-First Execution Gate
Let Polymarket's effective taker fee at price $p$ be $f(p) = r \cdot p(1 - p)$ (where $r$ is the market's `feeSchedule.rate`, `0` on fee-free markets), and let $\delta_{\text{AS}}(p)$ be an adverse-selection & queue-risk buffer (default `0.005–0.015`, calibrated in Phase 5).

Define **Expected Net ROI** at candidate execution price $p$:
$$\text{EV}_{\text{net}}(p) = \frac{\hat{p}_{\text{shrunk}} - p - c_{\text{fee}}(p)}{p}$$
where $c_{\text{fee}}(p) = 0$ for maker bids and $c_{\text{fee}}(p) = f(p)$ for taker orders.

**Two-Tier Execution Rule:**
1. **Passive Limit Entry (Default Mode):**
   - Compute maximum permissible bid price:
     $$p_{\text{bid}}^{\max} = \frac{\hat{p}_{\text{shrunk}} - \delta_{\text{AS}}}{1 + \tau_{\text{maker}}}$$
     where $\tau_{\text{maker}}$ is the minimum required net expected ROI for resting orders (default `0.15`, i.e., `+15%` net EV).
   - Post laddered resting limit bids at $\min(p_{\text{best\_bid}} + \text{tick},\; p_{\text{bid}}^{\max})$ (never crossing the ask), split into `2–6` clips refreshed periodically as $\hat{p}_{\text{model}}(t)$ updates. Cancel immediately if $p_{\text{bid}}^{\max}$ falls below resting order price (prevents stale-quote adverse selection).
2. **Selective Taker Override (Dislocation Mode):**
   - Cross the ask at $p_{\text{ask}}$ **only** if:
     $$\hat{p}_{\text{shrunk}} - p_{\text{ask}} - f(p_{\text{ask}}) - \delta_{\text{AS}} \ge \Delta_{\text{take}} \quad \text{AND} \quad \text{EV}_{\text{net}}(p_{\text{ask}}) \ge \tau_{\text{take}}$$
   - Default thresholds: $\Delta_{\text{take}} = +0.04$ (`+4pp` absolute edge above ask) and $\tau_{\text{take}} = 0.35$ (`+35%` net EV), ensuring spread-crossing occurs only on verified high-conviction stale quotes (e.g., fresh weather observation jump or sharp sports line move).

### 2.4 Layer 5 — Tail-Aware Sizing & 3-Tier Risk Architecture
Operate strictly from a **ring-fenced long-shot risk bankroll $B$** (100% isolated from core capital; individual position 100% loss is expected and acceptable).

1. **Single Binary Contract Sizing (Shrunken Fractional Kelly):**
   $$f_i = \lambda \cdot \max\!\left(0,\; \frac{\hat{p}_{\text{shrunk}, i} - p_i - c_{\text{fee}}(p_i)}{1 - p_i}\right), \qquad \lambda \in [0.15, 0.25]$$
   - Because $1 - p_i \approx 0.80\text{–}0.95$ and $\hat{p}_{\text{shrunk}, i} - p_i$ scales naturally with $p_i$, this automatically produces the positive probability-scaled sizing elasticity ($\beta > 0$) observed in surviving accounts while preventing over-betting on `< 5¢` tickets.
2. **Joint Mutually-Exclusive Sizing (NegRisk Ladders — Sleeve A):**
   For $K$ mutually exclusive bins in a single ladder with shrunken probabilities $\hat{p}_1, \dots, \hat{p}_K$ and prices $p_1, \dots, p_K$, solve the concave expected-log-wealth program over stake fractions $f_1, \dots, f_K \ge 0$ (selecting only bins where $\hat{p}_k > p_k$):
   $$\max_{f \ge 0} \sum_{k=1}^K \hat{p}_k \ln\!\left(1 - \sum_{j=1}^K f_j + \frac{f_k}{p_k}\right)$$
   and scale the resulting vector $f^*$ by $\lambda \in [0.15, 0.25]$. (This prevents naive independent Kelly from over-allocating when buying `2–3` adjacent bins in the same city-date temperature ladder.)
3. **Hard 3-Tier Structural Caps (Non-Negotiable Survival Guardrails):**
   - **Tier 1 — Single-Position Cap:** $f_i \le 1.5\%$ of $B$ (`<= 0.75%` if $p_i < 0.05$), and dollar stake $\le 20\%$ of resting orderbook depth within `2¢` of mid (capacity brake).
   - **Tier 2 — Parent Event / Ladder Cap:** $\sum_{i \in e} f_i \le 2.5\%$ of $B$ across all bins or strikes belonging to one underlying event.
   - **Tier 3 — Correlated Macro / Time-Factor Cluster Cap:**
     - *Crypto weekly asset factor:* $\sum_{i \in \text{week } W} f_i \le 4.0\%$ of $B$ across **all** correlated crypto barrier strikes expiring in the same settlement week (prevents `0xab51c5`-style `2026Q1` correlated drawdowns).
     - *Synoptic weather region:* $\sum_{i \in \text{region } R, \text{date } d} f_i \le 4.0\%$ of $B$ across geographically adjacent cities sharing one weather front.
     - *Portfolio total concurrent long-shot exposure:* $\sum_{\text{all open}} f_i \le 35\%$ of $B$ (maintains liquidity reserve for new dislocations and prolonged losing streaks).
4. **Drawdown Brake (Exploratory Survival Protocol):**
   - No tight low-variance stop-out (high-variance losing streaks are expected).
   - Soft throttle: if ring-fenced bankroll $B$ draws down `35%` from peak, halve $\lambda$ (`0.5×`) until live calibration/CLV audit confirms fair-value model integrity (distinguishing variance from structural model decay).

### 2.5 Layer 6 — Fair-Value-Gated Exit & Capital-Recycling Policy
Default behavior is **Hold-to-Resolution** (preserving full right-tail convexity). Early exit is triggered **exclusively** by three disciplined rules:
1. **Fair-Value Overshoot Exit (Active Convexity Capture):**
   - If the live Polymarket bid $p_{\text{bid}}(t)$ rises above the **updated** fair value plus an exit hysteresis buffer:
     $$p_{\text{bid}}(t) \ge \hat{p}_{\text{shrunk}}(t) + \epsilon_{\text{exit}} \qquad (\text{default } \epsilon_{\text{exit}} = \max(0.03,\; 0.15 \cdot \hat{p}_{\text{shrunk}}(t)))$$
   - Post a passive limit offer (or cross if overshoot $> 2\epsilon_{\text{exit}}$) to liquidate `50%–100%` of the position—capturing genuine retail overreaction / intraday spikes (as observed in `trader-08c288` & `trader-f2109c`) without imposing blind `2×` ceilings on underpriced winners.
2. **Pre-Settlement Capital Recycling (`SETTLEMENT_CASHOUT`):**
   - Whenever $p_{\text{bid}}(t) \ge 0.96$ on a virtually decided winner, liquidate `100%` immediately into resting bids to reclaim USDC for daily compounding rather than waiting `24h–72h` for UMA oracle finalization.
3. **Model-Invalidation Exit (Optional — Tested in Phase 5):**
   - If new external information drops $\hat{p}_{\text{model}}(t)$ sharply *while* the Polymarket bid remains stale ($p_{\text{bid}}(t) > \hat{p}_{\text{shrunk}}(t) + 0.02$), sell into the stale bid to salvage stake. Never panic-sell losing positions into empty `1¢–2¢` bids below fair value.

---

## 3. Sleeve Specifications

### 3.1 Sleeve A (Primary Proof-of-Concept & Statistical Laboratory): **Observable-State Weather Temperature Ladders**

- **Empirical Anchor:** Only niche independently replicated across **both** runs and both leaderboard & organic cohorts (`trader-08c288` `+93.8%` [CI `+18.4%` to `+158.1%`], organic `trader-f2109c` `+28.1%` [`+39.1%` Weather], `0x2b2866` `+115%`, `0x6f4682` `+124%`).
- **Strategic Role:** High-frequency statistical test bed (`100–300+` independent city-date events/month), enabling rapid validation of the `FV-PTB` fair-value, joint-Kelly, and passive-execution machinery within weeks rather than years. **Explicitly NOT designed as a large-capital standalone sleeve** due to proven ROI compression (`0x6a8d17` fell to `+5.5%` ROI at `$188k` cumulative / `$3.5k` concurrent).
- **Universe:** Liquid daily maximum-temperature NegRisk ladders in top-volume cities (London, NYC, Chicago, Miami, Seoul, Munich, Milan, Buenos Aires, etc.), filtered to ladders with $\ge \$5\text{k}$ daily volume and clean official METAR/Wunderground settlement station mapping.
- **Fair-Value Engine ($\hat{p}_{\text{model}}$):**
  1. Ingest multi-model numerical weather prediction ensembles (`ECMWF IFS` 51-member, `NOAA GEFS` 31-member, `HRRR` hourly CONUS, `NBM`) at every synoptic cycle (`00Z / 06Z / 12Z / 18Z`).
  2. Apply station-specific **EMOS (Ensemble Model Output Statistics)** bias correction + rounding-rule calibration matching Polymarket's exact resolution source (e.g., whole-degree °C/°F rounding at the specific ICAO airport station).
  3. **Intraday Conditioning (Final 24h):** Condition the remaining-day maximum distribution on live `METAR/ASOS` hourly/5-minute observations $T_{\text{obs,max}}(t)$: any temperature bin strictly below $T_{\text{obs,max}}(t)$ gets $\hat{p}_k = 0$, redistributing exact probability mass over reachable bins via truncated diurnal curve modeling.
- **Sleeve Parameters:**
  - Target band: `0.06 <= p <= 0.24`, selecting `1–3` adjacent bins per city-date via joint mutually-exclusive Kelly.
  - Entry window: `1h–36h` before daily local max peak.
  - **Hard Capacity Ceiling:** Cap total Sleeve A concurrent capital at `$2,000–$5,000` (median clip `$25–$150`) to stay inside the high-ROI liquidity regime.

---

### 3.2 Sleeve B (Primary Scalable Sleeve — Conditional on Phase 5 Quiet-Regime Replay): **Volatility-Anchored Crypto Barrier Tails**

- **Empirical Anchor:** `crypto_other` is the **only** major category positive in both unweighted (`+67.2% / +77.9%`) and stratum-weighted (`+29.4% / +28.8%`) trade tables in `85ea4c0040`, and the largest robust-account dollar generator (`14` accounts, `$0.80M` PnL; `$20k–$30k` concurrent capacity).
- **Explicit Risk Engineering Against Audited Fragilities:**
  - *Fragility 1 (Recurring crypto trap):* Strictly **exclude** `crypto_updown` (`-31%` weighted, `-40%` cohort, and driver of `80a0013ffc`'s `-67%` to `-97%` unsplit Crypto losses).
  - *Fragility 2 (Band mismatch):* Anchor primary targeting in **`0.07 <= p <= 0.25`** (where population stratum-weighted returns are `+28%` to `+38%`), rather than blind `<= 5¢` lottery buying (where weighted returns are `-7.7%` to `-75.4%`).
  - *Fragility 3 (`2026Q3` temporal concentration):* Enforce strict **weekly asset-factor cluster caps** (`<= 4.0%` of $B$ across all correlated BTC/ETH/SOL/altcoin strikes in the same settlement week) and gate advancement on positive out-of-sample expectancy across quiet regimes (`2026Q1`) as well as volatile regimes.
- **Universe:** Binary crypto price-target contracts on liquid assets with listed options markets or deep perpetual/spot history (BTC, ETH, SOL, XRP, major L1s), `1 day` to `28 days` to scheduled expiry. **Strictly classify contract payoff type:**
  - **One-Touch Barrier (`TOUCH`):** *"Will X reach / dip to \$K by date $T$?"*
  - **European Digital (`TERMINAL`):** *"Will X close above / below \$K on date $T$?"*
- **Fair-Value Engine ($\hat{p}_{\text{model}}$):**
  1. Extract market-implied volatility surface $\sigma_{\text{IV}}(K, T)$ from Deribit / CME crypto options (or HAR-RV / GARCH realized vol with fat-tail Student-$t$ / jump-diffusion calibration for assets without liquid options).
  2. For `TERMINAL` contracts, compute risk-neutral/physical digital probability $P(S_T \ge K)$ (or $\le K$) adjusted for empirical skew/kurtosis (avoiding Gaussian tail under-estimation).
  3. For `TOUCH` contracts, compute exact **first-passage (barrier-touch) probability** via jump-diffusion / Monte Carlo simulation calibrated to $\sigma_{\text{IV}}(K, T)$ and fat-tail jump intensity (anchored by the Brownian reflection benchmark where driftless touch probability is $2\Phi\!\left(-\frac{|\ln(K/S_0)|}{\sigma\sqrt{T}}\right) \approx 2 \times P_{\text{terminal}}$, capturing retail confusion between touch and terminal odds!).
  4. Apply a regime-aware **volatility-risk-premium haircut** (comparing implied vol vs. 7d/30d realized vol so the model doesn't overpay immediately *after* an already-priced volatility spike).
- **Sleeve Parameters:**
  - Default passive resting bids refreshed every `6h–24h`; hold by default; exit early only if $p_{\text{bid}}(t) \ge \hat{p}_{\text{shrunk}}(t) + \epsilon_{\text{exit}}$ (e.g., spot moves near barrier and retail overbids) or `>= 96¢` cash-out.
  - Observed capacity envelope: `$15k–$30k` concurrent (`$250–$3,000` per strike; `<= 4%` weekly factor cap).

---

### 3.3 Sleeve C (Conditional / Exploratory Probes — Gated on Phase 5 Live Data)

Neither of the following clears Phase 4 for immediate modeling without first passing targeted Phase 5 data gates:

#### Sleeve C1: Cross-Book Sharp-Consensus Sports Moneylines (`15¢–25¢`)
- **Why Conditional:** Both remediated runs proved unselected Sports loses (`-37.5%` ORG in `80a0013ffc`; `-13.4%` cohort & `+1.9%` weighted moneyline in `85ea4c0040`, with **zero** large directional sports holders surviving uncensoring).
- **Only Valid Edge Thesis:** Pure cross-venue fair-value lag—ingesting real-time devigged sharp sportsbook consensus (Pinnacle / Betfair Exchange Shin-devigged $p_{\text{sharp}}$) on binary head-to-head moneylines (Tennis, CS2/Dota 2, UFC, MLB/NBA/Soccer) in `0.15 <= p <= 0.25` (`4h–7d` pre-match), posting passive bids strictly when $p_{\text{sharp}} - p_{\text{poly,bid}} \ge +0.03$.
- **Gate:** Must prove in Phase 5 live orderbook recording that Polymarket resting books actually lag sharp lines enough after queue fill probability to clear zero EV.

#### Sleeve C2: Strictly Pre-Deadline Capitulation Overlay
- **Why Conditional:** `85ea4c0040`'s 5-wallet deadline cluster (`0xf1f06f`…`0xfd4263`) proved pre-`end_date` capitulation bids generated `64%–98%` of PnL (`+48%` to `+123%` ROI), **but** represented a single operator whose ROI decayed (`100% -> 34%`) and stopped operating in April 2026.
- **Only Valid Edge Thesis:** Passive resting bids (`0.03 <= p <= 0.15`) posted strictly `6h–24h` **before** scheduled `endDate` (zero post-`end_date` grace-window fills) on binary markets where one side dropped `> 25%` in 24h without a definitive settlement event.
- **Gate:** Must pass a late-2026 live shadow test proving the edge has not been permanently crowded out by automated bots since April 2026.

---

## 4. Parameter Summary Table (Phase 4 Baseline Defaults for Phase 5 Sweeps)

| Parameter | Core Default | Sleeve A (Weather) | Sleeve B (Crypto Barrier) | Sleeve C1 (Sharp Sports) |
| :--- | :---: | :---: | :---: | :---: |
| **Structure** | Binary only | Joint NegRisk Ladder | Binary (`TOUCH` & `TERMINAL`) | Binary Moneyline |
| **Price Band (`p`)** | `0.05 – 0.25` | `0.06 – 0.24` | `0.07 – 0.25` (`0.03–0.07` restricted) | `0.15 – 0.25` |
| **Ex-Ante Horizon** | `6h – 30d` | `1h – 36h` | `1d – 28d` | `4h – 7d` |
| **Shrinkage Weight ($w$)** | `0.25` | `0.30 – 0.35` | `0.20 – 0.30` | `0.50` *(sharp market consensus)* |
| **Min Maker Net EV ($\tau_{\text{maker}}$)** | `+15%` | `+20%` | `+20%` | `+12%` (`>= +3pp`) |
| **Taker Override ($\Delta_{\text{take}} / \tau_{\text{take}}$)** | `+4pp / +35%` | `+6pp / +45%` | `+5pp / +40%` | `+4pp / +20%` |
| **Kelly Fraction ($\lambda$)** | `0.20` | `0.15 – 0.20` (Joint) | `0.15 – 0.20` | `0.20` |
| **Single-Pos / Event / Cluster Cap** | `1.5% / 2.5% / 4.0%` | `1.0% / 2.0% / 4.0%` | `1.5% / 2.5% / 4.0%` (weekly) | `1.5% / 1.5% / 6.0%` (daily slate) |
| **Primary Exit Policy** | Hold + FV-Overshoot + `96¢` | Hold + FV-Overshoot + `96¢` | Hold + FV-Overshoot + `96¢` | Hold (or in-play FV exit) |
| **Target Concurrent Capacity** | — | `$2k – $5k` | `$15k – $30k` | `$25k – $100k+` *(if validated)* |
