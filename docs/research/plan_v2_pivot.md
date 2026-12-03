# Polymarket Pivot Research Plan — Almost-Surebets & Synthetic Long-Shot Parlays (Track A)

> **Document Status:** Final v1.3 (**Locked & Ready for Execution** — Track A Prioritized; Track B Deferred; Cycle 1 Anti-Regression Registry Included)  
> **Location:** `docs/research/plan_v2_pivot.md`  
> **Context:** Following the Phase 5 **HOLD** verdict on outright long-shot buying (`FV-PTB` Sleeves A/B held pending 4–6 week live-recorder shadow evaluation; C2 killed; C1 pending depth check), active research pivots exclusively to **Track A: Almost-Surebets (`80¢–99.5¢`) & Synthetic Long-Shot Parlays**, while keeping the `research-server` live recorder running. **Track B (Stink Bids / Order-Book Liquidity Traps)** is parked in Appendix A as a **potential future direction**.  
> **Execution Status:** Research has **not** started. This document captures the Track A scope, methodology, Cycle 1 anti-regression guardrails, and evaluation framework for sign-off before execution.

---

## 1. Strategic Rationale: Why Pivot to Track A?

Phases 1–5 of the outright long-shot study (`80a0013ffc`, `85ea4c0040`, and `E1–E4`) established two high-confidence empirical facts about Polymarket:
1. **Favorite-Longshot Bias (FLB) is structural and asymmetric on Polymarket:** Outright `< 10¢` long-shots lose `-28%` to `-97%` and NegRisk tails lose `-32%` to `-90%`, while **`90¢+` heavy favorites earned statistically significant positive ROI** (`+1.0%` maker / `+0.7%` taker, `98.9%` realized hit rate vs. `98.2%` mean price, 95% CI strictly above zero across `12.46M` fills).
2. **Polymarket's midpoint already prices public deterministic/flat-vol models**, and slow passive bids in the `< 25¢` tail suffer severe adverse selection (`15.9%` vs. `38.2%` in Weather; `10.2%` vs. `18.6%` in Crypto).

**Track A flips to the empirically positive-EV side of the Polymarket book** across two linked sub-tracks:
- **Sub-Track A1 — Standalone Almost-Surebets (Heavy-Favorite Harvesting):** Harvest `+EV` heavy favorites (`80¢–99.5¢`) optimized for **annualized net yield on locked USDC** (explicitly accounting for UMA settlement lag) while engineering hard ex-ante filters against left-tail "steamroller" upsets and oracle ambiguity.
- **Sub-Track A2 — Synthetic Long-Shot Parlays:** Investigate whether chaining or combining vetted `+EV` almost-surebets—either via **sequential rolling ladders** (reinvesting across $k$ consecutive standalone CLOB favorites with zero native-combo vig) or **positively correlated multi-leg combos** ($P(A \cap B) > P(A)P(B)$)—can construct a **positive-EV synthetic long-shot** with bounded downside and `3×–20×` convex upside.

---

## 2. Objective Functions, Payoff Geometry & Adapted Risk Gates

| Dimension | Sub-Track A1: Standalone Almost-Surebets | Sub-Track A2: Synthetic Long-Shot Parlays |
| :--- | :--- | :--- |
| **Payoff Geometry** | **Negatively skewed** (`90%–99%` win rate; rare `-100%` left-tail shock wipes 15–50 wins) | **Engineered positive skew** (tiny ring-fenced stake rolled across $k$ `+EV` favorite legs $\to$ `3×–20×` target payout) |
| **Primary Objective** | **Annualized Net Yield on Locked Capital (`EV / locked-USDC-day`)** vs. USDC risk-free hurdle (`~4–5%` APY) + **Left-Tail CVaR** | **Compound Expectancy $(p/q)^k - 1$**, **Geometric Growth vs. Ring-Fenced Target Hit Rate**, & **Correlation-Adjusted Variance** |
| **Core Failure Modes** | Surprise upsets, UMA oracle ambiguity/disputes, capital lockup (`> 7–30d` dead carry), correlated-slate crashes (e.g., election night / crypto shock) | Compounded spread/vig drag on native parlays, hidden negative correlation, over-chaining ($k$ too high causing ruin), inferior geometric growth vs. standalone fractional Kelly |
| **Hard Risk Guardrails** | Strict per-event cap (`<= 2%–5%`), **zero** UMA-ambiguous wording, correlated-cluster cap, explicit `hours-to-redemption` ceiling | Strictly **ring-fenced micro-bankroll**; zero-vig sequential rolling preferred over native combos unless verified correlation edge `> vig` |

---

## 3. Cycle 1 Anti-Regression Registry (Bugs, Errors & Gaps That Must NOT Repeat)

Every bug, distortion, and data gap uncovered during our forensic audits of Cycle 1 (`80a0013ffc`, `85ea4c0040`, and Phase 5 `E1–E4`) is codified below as a **mandatory engineering & methodology rule** for Track A:

| # | Cycle 1 Bug / Error / Gap | Where Found | Impact in Cycle 1 | Mandatory Prevention Rule in Track A |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **Ex-post `closedTime` & midnight-UTC horizon clocks** | `85ea4c0040` (pass 1), `80a0013ffc` (`stage2_classify.py:274`), `E1` (`endDate=12:00Z`) | Leaked outcomes ("by date X" YES closes early); gave 65% of trades negative `hours_to_res` | **Always use ex-ante scheduled event/measurement lock timestamps** verified per domain. Never use realized `closedTime` as an ex-ante clock; explicitly log UMA settlement delay (`closedTime - endDate`) separately for capital-velocity math. |
| **2** | **Outcome-conditioned asymmetric filtering** | `80a0013ffc` (`stage2_classify.py:319`) | `hours_to_res < 1.0 and settled_price == 1.0` deleted 93 normal winners (`+$10.05M`) while keeping 601 losers (`-$960k`), fabricating fake FLB & horizon curves | **Zero outcome-conditioned filters.** Every late-entry, stale-quote, or settlement-window cutoff MUST be applied **100% symmetrically** to winners and losers before inspecting `settled_price`, with symmetric exclusion counts logged. |
| **3** | **Future-print lookahead in taker gating** | Phase 5 (`weather/sim.py:86-92, 185-192`) | Gating `tak_ok` at `t0` on future 2h `a_vwap` (`(t0, t0+2h]`) instead of causal `ask(t0)` artificially inflated Weather taker ROI (`+24.5%` vs. `-14.9%` passive) | **Strict causal gate vs. fill separation:** All signals, triggers, and order gates MUST read strictly `<= t0` (with publication lags); fill execution reads strictly `> t0`. Unit-test causality explicitly. |
| **4** | **Ex-post exit-mode endogeneity & unresolved asymmetry** | `80a0013ffc` (`stage2_classify.py:324-354`) | Labeled `88¢–99.9¢` winner cash-outs as `CONVEXITY_SWING` (`99.8%` of `trader-08c288`'s swing PnL) and included unresolved winning exits while dropping unresolved losing holds | Always separate `SETTLEMENT_CASHOUT (>= 0.85/0.96)` from true early exits (`< 0.85`), and evaluate resolved vs. open positions **symmetrically**. |
| **5** | **Cross-status `(CLOSED, REDEEMABLE)` double-counting & `REDEEM`-only bias** | `85ea4c0040` (`09_wallet_registry.py:33`), `80a0013ffc` | Deduplicating with `status` double-counted `31,412` rows; `REDEEM`-only fallback dropped un-redeemed losers as "open" | Deduplicate positions strictly on `(queried_wallet, proxy_wallet, token_id)` (**dropping `status`**) BEFORE computing two-sided exposure, PnL, or ROI. Always use authoritative CLOB `tokens[].winner` / Gamma resolved outcomes. |
| **6** | **NegRisk conversion/split `avg_price` distortion & unpaginated checks** | `85ea4c0040` (`13_verify_priority.py:25`) | `avg_price * total_size` failed on converted/split tokens; unpaginated `limit=1000` missed heavy converters; structural accounts inflated base rates | Fully paginate `/activity` (`CONVERSION`, `SPLIT`, `MERGE`) for all priority wallets, verify imputed cost against actual `BUY` fills, and report structural accounts separately in base rates. |
| **7** | **Volume unit mismatch, dust prints & unweighted pooling** | `85ea4c0040` (`06_build_trades.py:46`, `07_calibration.py:96`) | `taker_usd >= 10k` vs. Gamma `10k` *share* volume dropped `15.8%` of markets; `<$10` dust & post-decision prints fabricated a `>50%` martingale violation; unweighted tables hid stratum-weighted collapse | Match volume filters to Gamma's native **share-volume** unit; restrict excursion/CLV prints to pre-decision, non-dust (`>= $10`), executable side; always report **both unweighted and stratum-weighted** population tables. |
| **8** | **Pagination left-censoring, non-interleaved seeds & exact-`size` join bugs** | `85ea4c0040` (`05_pull_wallets.py`, `12_dossiers.py:79`), `80a0013ffc` (`stage2_ingest.py:187`) | `--max-pages 15` truncated 71 non-MM whales (`/positions` sorts descending by PnL); `[:125]` dropped 100% Finance / 93% Tech; exact-`size` join misclassified takers as makers; `peak_concurrent_cost` ignored early exits | Round-robin interleave category seeds; uncensor high-activity non-MM wallets before asserting capacity ceilings; use fee-tolerant nearest-size maker/taker joins; release locked capital at **actual exit or `REDEEM` timestamp** (essential for Track A annualized yield!). |
| **9** | **Statistical clustering, operator cloning, passive capacity optimism & prose-vs-CSV slips** | `80a0013ffc`, `85ea4c0040`, `E2` (`sim.py:181`, `FINDINGS.md:87`), `E3` (`FINDINGS.md:40`) | `condition_id` clustering understated NegRisk CIs; 5 synchronized wallets were 1 operator; `ex-top-3` misused as kill gate; `crypto/sim.py` used all hit-bid vol (not strictly-through); `total_return` read as final equity in `E2` | Always use **Owen two-way cluster bootstraps** (`canonical_event × settlement_week`, `>= 2,000` draws); check wallet start/stop dates for operator clustering; use strictly-through volume (`_through_volume`) for passive fill caps; keep `ex-top-3` diagnostic only; **programmatically verify every prose number against CSVs** before finalizing any doc. |
| **10** | **Historical orderbook & external-archive blind spots** | `80a0013ffc` (`88–96%` missing CLOB history), `E1`/`E2`/`E4a` | No historical book depth/queue, no pre-2026-09 weather ensembles or Deribit IV surface, `E4a` blocked on odds key | **Extend `00_live_book_recorder` on `research-server` at Track A kickoff** to log live `80¢–99.5¢` orderbook depth, spread, and UMA settlement delays immediately alongside historical tape analysis. |

---

## 4. Track A Execution Plan (Full Research $\to$ Model $\to$ Experiment Lifecycle)

```mermaid
flowchart LR
    S1["Stage 1: Literature Review<br/>(FLB Right-Tail, Bond/Carry,<br/>Oracle Risk, Parlay Math)"] --> S2["Stage 2: Polymarket Empirical Study<br/>(80c-99.5c Calibration, Left-Tail Autopsy,<br/>Bond Harvester Reverse-Eng, Parlay Audit)"]
    S2 --> P3["Phase 3/4: Synthesis &<br/>Model Spec (A1 Yield + A2 Synthetic Parlay)"]
    P3 --> P5["Phase 5: research-server Replay,<br/>Live Book Shadow & Left-Tail MC"]
```

### 4.1 Stage 1 — Academic & Practitioner Literature Review
- **Heavy-Favorite / Bond-Carry Economics:** Empirical FLB right-tail returns (`80¢–99.5¢`) across prediction markets (Polymarket, Kalshi, PredictIt, Intrade, Betfair), short-dated OTM put-selling / volatility-risk-premium carry, and left-tail crash risk ("peso problem" / jump-to-default).
- **Resolution & Oracle Mechanics:** UMA optimistic-oracle dispute risks, ambiguous contract wording, and settlement-delay capital lockup costs (comparing net annualized yield vs. DeFi/T-bill risk-free rates).
- **Parlay & Synthetic Long-Shot Theory:**
  - Formal mathematical comparison of (a) independent fractional Kelly across $k$ `+EV` favorites vs. (b) sequential rolling compounding chains ("synthetic parlays") vs. (c) simultaneous multi-leg combos.
  - Conditions where **positive correlation** ($P(A \cap B) > P(A)P(B)$) creates genuine multi-leg combo mispricing vs. when compounded vig destroys EV on native parlays.
- **Deliverables:** Annotated literature matrix (deduplicated, API-verified, explicit `evidence_depth`), trap/regime taxonomy (`T`/`P`), and testable Stage 2 hypotheses.

### 4.2 Stage 2 — Polymarket Empirical Analysis & Reverse-Engineering
*(Reuses `research-server:/srv/longshot-data/` where applicable, plus targeted pulls for `80¢–99.5¢` markets and favorite-specialist wallets.)*

1. **Population-Level Heavy-Favorite Calibration (`80¢–99.5¢`):**
   - Granular bands: `80–85¢`, `85–90¢`, `90–95¢`, `95–98¢`, `98–99.5¢`.
   - Report **both** per-trade net ROI AND **annualized net yield on locked capital** (`ROI * 365 / total_lock_days`, measuring `total_lock_days` from entry to actual settlement/redemption — explicitly separating pre-`endDate` hold time from post-`endDate` UMA settlement lag!).
   - Stratify by: maker vs. taker, unweighted vs. stratum-weighted, category (Sports, Crypto, Weather, Politics, Economics, Tech, Culture), Binary vs. NegRisk, and ex-ante `time_to_scheduled_end` (`< 6h`, `6–24h`, `1–3d`, `3–7d`, `7–30d`, `> 30d`).
2. **The `90¢+` Left-Tail Autopsy (Critical Safety Deliverable):**
   - Inspect **every** `90¢+` market in the sample that resolved to `0` (`-100%` upset) and classify its failure mode:
     - Genuine live sports/crypto/weather reversal,
     - Breaking-news / geopolitical shock,
     - UMA oracle dispute / ambiguous resolution wording,
     - Thin-book stale print / non-executable quote.
   - Quantify how much left-tail loss is **ex-ante filterable** (e.g., banning ambiguous wording, long lockups, thin books, or specific high-upset categories).
3. **Wallet-Level Reverse-Engineering ("Bond Harvesters" & "Favorite Whales"):**
   - Dual-cohort discovery (outcome-agnostic high-favorite-activity wallets + leaderboard seeds, fully uncensored with no `--max-pages 15` truncation), strictly excluding two-sided MMs and structural NegRisk converters.
   - Explicitly separate **two distinct sub-archetypes**:
     - *Pre-Resolution Almost-Surebet Harvesters* (entering `85¢–98¢` strictly before `endDate`), vs.
     - *Post-Outcome Settlement-Delay Arbitragers* (buying `98¢–99.8¢` *after* the real-world event is decided to harvest `0.2%–2%` over the `24h–72h` UMA settlement window — a distinct, valid carry archetype that must be measured cleanly on its own).
   - Rank by **annualized return on exit-adjusted peak concurrent capital**, **event breadth**, **quarterly consistency**, and **left-tail drawdown survival**.
4. **Parlay / Synthetic Long-Shot Feasibility Audit (`A2`):**
   - Audit Polymarket's native multi-leg/parlay markets (spread, liquidity, implied vig) vs. **synthetic sequential rolling ladders** built from standalone `85¢–98¢` CLOB markets.
   - Measure empirical cross-event correlation among simultaneously open `90¢+` favorites (same-day sports slates, same-week crypto targets, same-night elections) to test both left-tail cluster risk (for A1) and positive-correlation combo potential (for A2).

### 4.3 Phase 3/4 — Unified Model Theorization
- **Model A1 (Standalone Almost-Surebet Yield Engine):** Ex-ante left-tail exclusion filters (oracle clarity, volume/depth floor, lockup ceiling, category/structure screen) + passive/selective-taker entry gated on **minimum annualized yield (`EV / lock_day`)** + **CVaR-constrained fractional Kelly** with strict per-event & correlated-slate caps.
- **Model A2 (Synthetic Long-Shot Parlay Engine):** Ring-fenced micro-bankroll sequentially rolling $k$ vetted `+EV` Model A1 legs (e.g., $k \in [10, 25]$, targeting `3×–20×` synthetic long-shot payouts with zero native-combo vig), with explicit mathematical & empirical comparison against standalone Model A1 Kelly sizing (and optional positively correlated combo module if Stage 2 evidences mispriced correlation).

### 4.4 Phase 5 — `research-server` Replay, Live Book Shadow & Left-Tail Monte Carlo
- Extend `00_live_book_recorder` on `research-server` to capture live `80¢–99.5¢` books (depth, spread, queue realism) and UMA resolution latency.
- Historical causal replay on `research-server` for Model A1 & Model A2 (strictly enforcing all 10 anti-regression rules from Section 3).
- **Left-Tail Stress Monte Carlo (`10,000` correlated-cluster paths):** Explicitly stress-test correlated upset clusters (e.g., `2×` and `3×` historical upset rate) to verify survival bounds and annualized net yield vs. USDC risk-free hurdle.

---

## 5. Locked Calibration Decisions

1. **Execution Mode:** **Single-agent on `research-server`**, directly reusing existing raw archives in `/srv/longshot-data/` and syncing reproducible code, compact tables, and reports cleanly into ``.
2. **Sub-Track A2 Parlay Scope:** Cover **both** sequential rolling ladders (chaining $k$ consecutive standalone `+EV` favorites with zero native-combo vig) **and** simultaneous correlated multi-leg combos ($P(A \cap B) > P(A)P(B)$).
3. **Sub-Track A1 Annualized Yield Hurdle:** **`>= 10%` annualized net yield on locked USDC** (after fees, spread, UMA settlement lockup, and left-tail upsets)—an exploratory bar comfortably above `~4–5%` USDC risk-free yield.

---

## Appendix A: Potential Future Direction (Deferred) — Track B: Stink Bids (Order-Book Liquidity Traps)

> **Status:** **Deferred / Parked** until Track A completes its Research $\to$ Experimentation cycle.

- **Concept:** Rest deep off-market passive bids (`20%–50%` below mid) on thin Polymarket CLOBs to catch fat-finger market sweeps, forced dumps, or in-play overreactions (extending Cycle 1's `A9` in-play collapse archetype `0x1b9a92`), paired with **real-time shock cancellation** (external spot/news/complement triggers) and **mandatory fast mean-reversion exits** (`15m–2h` time-stop; never hold blindly to expiry).
- **Why Deferred:** High adverse-selection risk (breaking-news pickoffs) and high USDC collateral-lockup opportunity cost; lower prior probability of net positive expectancy than Track A's empirically confirmed `90¢+` FLB right tail.
- **First Gate When Revisited:** Run a lightweight **Historical Flash-Dislocation Census** on `research-server`'s existing trade archive (scanning `>= 15¢` / `>= 30%` intra-hour drops to measure mechanical rebound rate vs. permanent news-shock rate and annualized PnL per locked-collateral-day) *before* building any live cancel/replace engine.
