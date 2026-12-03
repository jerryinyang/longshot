# Phase 3: Cross-Run & Cross-Stage Synthesis

> **Document Status:** Consolidated Phase 3 Specification  
> **Inputs:** Remediated independent research runs [`80a0013ffc`](file://research/80a0013ffc/README.md) and [`85ea4c0040`](file://research/85ea4c0040/README.md), governed by [plan.md](file://docs/research/plan.md).  
> **Epistemic Stance:** Exploratory discovery with strict measurement hygiene (`plan.md` §2). Both underlying runs underwent forensic code auditing, bug remediation, and full re-verification prior to consolidation.

---

## 1. Executive Advancement Verdict: **CONDITIONAL ADVANCE**

**Does credible evidence of positive-expectancy long-shot potential with repeatable mechanisms exist on Polymarket?**  
**Yes—but strictly in narrow, fair-value-anchored pockets with bounded capacity.** Generic, heuristic, or category-label long-shot buying fails decisively across every independent view in both runs.

| Synthesis Conclusion | Supporting Cross-Run Evidence | Confidence |
| :--- | :--- | :---: |
| **Unselected long-shot buying loses heavily** | `80a0013ffc` `ORGANIC_FLOW` baseline: **`-37.0%` ROI** (`n = 1,120`, `L1O = -54.9%`). `85ea4c0040` sampled takers `< 10¢`: **`-28%` to `-96%`** unweighted (`-21%` to `-97%` weighted); `715` outcome-agnostic accounts lost **`-10.4%`** on `$76.0M` (`996` cohort accounts lost **`-16.2%`** on `$104.0M`). | **High** |
| **Market structure & execution costs dominate raw edge** | Outright NegRisk tails lose **`-32%` to `-77%`** unweighted (`-20%` to `-90%` weighted) in every band; `> 30d` lockups lose **`-31%` to `-51%`** (`85ea4c0040`) and **`-47.8%`** (`80a0013ffc` LB); passive makers outperform takers by **`5–53pp`** across bands (`85ea4c0040`) and represent **`89.2%`** of robust directional dollar volume vs. **`42.7%`** baseline. | **High** |
| **Mechanical `2×–5×` convexity swinging is NOT a standalone edge** | Once `>= 85¢` settlement cash-outs are separated (`80a0013ffc`), true `CONVEXITY_SWING` (`< 85¢`) loses **`-8.9%`** (ORG) and **`-14.6%`** (LB). Once dust (`< $10`) and post-decision prints are removed (`85ea4c0040`), SELL-side `2×` touch rates sit strictly **`< 50%`** (`31%–49%`) in every band, reconciling data with martingale bounds. | **High** |
| **Capacity is empirically small (no hidden institutional sports/long-shot whales)** | Uncensoring `69/71` truncated high-activity non-MM accounts (`85ea4c0040`) revealed `51` were two-sided market makers and `13` had `< 10%` LS focus; **zero** large directional sports holders survived. Exit-adjusted peak concurrent LS exposure across 33 robust directional deep dives is **`$0.6k–$64.8k`** (median **`$8.1k`**). | **High** |
| **Daily Weather ladders show cleanest replicated positive expectancy (at tiny scale)** | Replicated across **both** runs and across both leaderboard and organic cohorts: `trader-08c288` (`+93.8%`, CI `[+18.4%, +158.1%]`, 48 ev) + organic `trader-f2109c` (`+28.1%`, `+39.1%` Weather, 44 ev) in `80a0013ffc`; `0x2b2866` (`+115%`, 149 ev) + `0x6f4682` (`+124%`, 104 ev) in `85ea4c0040`. **Scale cliff proven:** stratum-weighted population ROI compresses to `+6.9% / -6.4%`, and uncensored `0x6a8d17` (`$188k` across 4,016 events) compresses to **`+5.5%`** (`Z = 0.06`). | **Moderate (tiny scale) / Low (at scale)** |
| **Crypto barrier (`crypto_other`) tails are the sole broad positive-weighted category, but regime-fragile** | Positive in `85ea4c0040` trades both unweighted (`+67% / +78%`) and stratum-weighted (`+29.4% / +28.8%`, concentrated in `10–25¢`, CIs spanning zero), backed by 14 robust accounts (`$0.80M` profit). **Fragility:** flagship `0xab51c5` made `93%` of PnL in `2026Q3` (`98.6%` in 3 consecutive weeks; ex-top-3-weeks `+3.0%`) and `105%` at `<= 5¢`; `80a0013ffc` unsplit Crypto lost `-67%` to `-97%`; `85ea4c0040` cohort lost `-15.3%`. | **Low–Moderate** |
| **Pre-deadline capitulation & Sharp-book Sports require live Phase 5 verification** | `85ea4c0040` found a 5-wallet single-operator deadline cluster earning `64%–98%` of PnL strictly pre-`end_date` (`+48%` to `+123%` ROI), but ROI decayed (`100% -> 34%`) and stopped in Apr 2026. Unselected Sports loses (`-37.5%` ORG in `80a0013ffc`; `-13.4%` cohort and `+1.9%` weighted moneyline in `85ea4c0040`), so Sports is viable **only** with an external sharp-odds feed. | **Low–Moderate** |

---

## 2. Independent Run Comparison & Reconciliation

### 2.1 Methodological Complementarity
The two remediated runs approached Polymarket from complementary angles, making their post-remediation agreement unusually informative:

| Dimension | Run `80a0013ffc` (Remediated) | Run `85ea4c0040` (Remediated) | Synthesis Takeaway |
| :--- | :--- | :--- | :--- |
| **Stage 1 Corpus** | `32` focused sources (`31` API-verified across OpenAlex & arXiv, 2025–2026 Polymarket focus) | `133` deduplicated unique sources (`89` PR, `31` WP, `13` practitioner; `44` local PDFs; custom Kelly scripts) | Combined literature foundation is comprehensive across all 4 pillars (A–D). |
| **Empirical Scope** | Wallet-centric panel: `227` wallets (`140` round-robin LB + `87` organic), `492k` activity rows, `7,087` Gamma / `7,076` CLOB markets, `2,002` clean resolved LS positions | Triangulated 3-view market + wallet panel: `497k` markets (`$87.3B`), `2,808` stratified markets (`12.46M` fills, `643k` wallets), `2,251` dual-cohort wallets (`996` clean cohort, `$104.0M`), `7,200` price paths | `85ea4c0040` provides population & structural calibration; `80a0013ffc` provides an independent wallet sample & strict `SETTLEMENT_CASHOUT` decomposition. |
| **Resolution & Ex-Ante Clocks** | Scheduled Gamma `endDate`, symmetric `< 1h` cutoff, canonical event clustering (`n_boot = 2,000`), `L1O`/`L2O` sensitivity | Ex-ante scheduled `end_date` + share-volume `>= 10k` filter, `event_id` bootstrapping, unweighted + stratum-weighted tables, pre-end vs. `0–24h` grace split | Both independently confirmed that ex-post close times & asymmetric snipe cutoffs create massive spurious positive returns. |
| **Maker / Taker & Exit Fidelity** | Direct `/v2/trades?taker_only=true` on dossiers; clean 4-way exit split (`HOLD`, `SETTLEMENT_CASHOUT`, `CONVEXITY_SWING`, `PARTIAL_FREE_ROLL`) | Exact `100%` `taker_only` match on `12.46M` fills + fee-tolerant dossier matching; pre-decision non-dust SELL-side MFE; exit-adjusted concurrent capital | Combined view establishes exact passive vs. active economics and separates true swings from `85¢+` cash-outs. |
| **Shared Remaining Blind Spots** | Archived CLOB `prices-history` missing on `88%–96%` of settled tokens (H6 untestable); no orderbook depth | No historical orderbook snapshots (queue position / fill probability inferred from fills); no direct Polygon RPC log check; no cross-wallet funding-graph clustering | **Directly mandates live orderbook & midpoint recording as Step 1 of Phase 5.** |

### 2.2 Explicit Reconciliation of Divergent Findings

Where the two runs appeared to disagree, forensic reconciliation explains the exact structural cause:

1. **Crypto (`-67.3%` ORG / `-97.2%` LB in `80a0013ffc` vs. `+29.4% / +28.8%` weighted `crypto_other` in `85ea4c0040`):**
   - **Cause:** Granularity of category taxonomy. `80a0013ffc` pooled all crypto contracts together—where high-frequency recurring up/down markets (`crypto_updown`, `188k` markets in Polymarket's universe) and cheap lottery prints dominate losses. `85ea4c0040` split `crypto_updown` (**`-30.5% / -30.7%` weighted**, **`-40.4%` cohort**) from **`crypto_other`** (multi-day/multi-week price-target barrier & launch contracts: **`+29.4% / +28.8%` weighted** in `10–25¢`, though cohort buyers still lost `-15.3%`).
   - **Resolution:** Strictly **ban** recurring `crypto_updown` contracts; isolate binary barrier/price-target contracts (`crypto_other`) for a dedicated quiet-vs-volatile volatility replay in Phase 5.
2. **Culture / Tech (`+97.5%` LB `[+5.4%, +221.1%]` & `-3.7%` ORG in `80a0013ffc` vs. `-20%` to `-54%` in `85ea4c0040`):**
   - **Cause:** Sample composition. `80a0013ffc`'s positive `Culture/Tech` LB cell (`66` positions) reflects concentrated specialist outliers (notably `trader-42b0a2` on Eurovision 2026 televote sub-markets, `N = 7` events, `+501.9%`), whereas `85ea4c0040`'s `2,808`-market population sample proves that unselected Culture (`-27% / -20%`) and Tech (`-39% / -54%`) long-shots lose heavily.
   - **Resolution:** Reject Culture/Tech as a broad category rule; recognize that isolated specialist wins (`A1` / `A6` in `85ea4c0040`; `trader-42b0a2` in `80a0013ffc`) reflect private/niche domain models rather than a systematic market-wide anomaly.
3. **Maker Share of Winners (`36.0%` median dossier maker share in `80a0013ffc` vs. `89.2%` robust directional maker share in `85ea4c0040`):**
   - **Cause:** Sample selection mix. `80a0013ffc`'s 17 positive-EV dossiers were dominated by directional domain/catalyst takers & hybrid selectors (`trader-9af893`, `trader-42b0a2`, `0x7795`, `trader-08c288` `18.6%` maker USDC / `78.8%` maker fill count), whereas `85ea4c0040`'s `71` robust accounts consist of `42` generalist passive flippers (`90%–98%` passive) + `21` directional holders (whose maker shares range from `0%` [`0x530e6c`] to `92%` [`0xe700c3`]).
   - **Resolution:** **Passive entry is a crucial cost-saver (`5–53pp` ROI improvement) and mandatory for low-edge strategies, but is neither sufficient without fair value (`trader-9c0f57` `79%` maker lost `-$327k`; `trader-bf647f` `77%` maker lost `-22.3%`) nor strictly required when an external fair-value model detects a large stale-quote dislocation (`p_model >> ask`).**
4. **Exit Policy (`CONVEXITY_SWING` drag reduction in `80a0013ffc` vs. Flipper `1.1–1.5×` & Selector Hold Preference in `85ea4c0040`):**
   - **Resolution:** Both runs fully agree once `SETTLEMENT_CASHOUT` (`>= 85¢`) and dust prints are stripped out: (a) **blind mechanical `2×` take-profit rules fail**; (b) flippers profit solely from `1.1–1.5×` passive bid-ask bounce on cheap ticks (zero selection skill); (c) **fair-value holders lose money when they sell winners prematurely** (`0xab51c5` gave up `$101k` vs. holding), and should **hold by default**, exiting early *only* when the market bid exceeds updated fair value (or cashing out at `>= 96¢` to recycle capital before UMA settlement).

---

## 3. Unified Mechanism-to-Evidence Scorecard (Stage 1 $\leftrightarrow$ Stage 2)

### 3.1 Confirmed Negative-EV Traps (Hard Exclusions for Phase 4)

| ID | Trap Mechanism (Stage 1) | Consolidated Stage 2 Evidence (`80a0013ffc` + `85ea4c0040`) | Phase 4 Design Rule |
| :--- | :--- | :--- | :--- |
| **T1** | **Unselected `< 10¢` Taker Buying** | Takers lose `-28%` to `-97%` below `10¢` (`85ea4c0040`); `ORGANIC_FLOW` loses `-37.0%` (`80a0013ffc`). | **Hard Ban** on `< 2¢` directional buying; `< 5¢` permitted only under extreme external fair-value divergence. |
| **T2** | **Long-Dated Capital Lockup (`> 30d`)** | Worst executed horizon in both runs: `-31%` maker / `-45% to -51%` taker (`85ea4c0040`); `-47.8%` LB / `-68.1%` ORG `L1O` (`80a0013ffc`). | **Hard Filter:** Require ex-ante `time_to_scheduled_end <= 30 days`. |
| **T3** | **Headline / Narrative YES Contracts** | Politics (`-21%` to `-57%`), Elections (`-37%` to `-73%`), Geopolitics (`-18%` to `-46%`), Culture/Tech (`-20%` to `-54%` broad), and recurring `crypto_updown` (`-31%` to `-40%`). | **Hard Exclusion** of narrative/political/recurring-crypto buckets unless backed by an audited quantitative model. |
| **T4** | **Outright Multi-Outcome (NegRisk) Tails** | Cleanest structural split: NegRisk loses **`-32%` to `-77%`** unw. (**`-20%` to `-90%`** weighted) across every price band (`85ea4c0040`). | **Binary Default;** NegRisk permitted **only** when modeling the entire mutually-exclusive ladder jointly (e.g., Weather). |
| **T5** | **Last-Minute Taker Sweeps (`< 6h`)** | Takers `< 6h` lose `-30%` unw. / `-43%` weighted (`85ea4c0040`); `1h–24h` ORG loses `-34.2%` (`80a0013ffc`). | **Default `< 6h` Taker Ban** (override allowed strictly for live observable-state weather ladders & verified sharp-line updates). |
| **T6** | **Over-Betting & Correlated Cluster Blindness** | Cohort ROI degrades monotonically with ticket size (`-8.2%` at `$10–100` to `-26.6%` at `> $10k`); `0xab51c5` lost `-71.4%` in `2026Q1` and had `98.6%` of PnL in 3 correlated crypto weeks. | **Shrunken Fractional Kelly + Correlated-Factor Cluster Caps** (weekly asset, synoptic region, daily slate). |
| **T7** | **Blind Mechanical `2×` Take-Profit / Spread Crossing** | Pre-decision SELL-side `2×` touch `< 50%` everywhere (`31%–49%`); true `CONVEXITY_SWING` negative in aggregate (`-8.9%` ORG / `-14.6%` LB); takers drift `-7.5%` to `-23.6%` in 24h. | **No blind take-profit rules;** passive limit entry by default; cross spread only when edge clears fee + adverse-selection buffer. |
| **T8** | **Thin / Illiquid Neglected Markets** | Worst executed returns sit in the smallest volume tiers (`-41%` to `-66%` weighted below `30k` volume in `85ea4c0040`). | **Minimum Volume & Resting-Depth Floor** (reject illiquid traps where displayed prices are non-executable). |

### 3.2 Candidate Positive-EV Mechanisms Carried Into Phase 4

| ID | Positive Mechanism (Stage 1) | Consolidated Stage 2 Evidence | Role in Phase 4 Unified Model |
| :--- | :--- | :--- | :--- |
| **M1** | **External Fair-Value Dislocation (`P5`)** | Common denominator of **every** durable holder archetype: Weather ensembles (`trader-08c288`, `trader-f2109c`, `0x2b2866`, `0x6f4682`), Crypto barrier vol (`0xab51c5`, `0x530e6c`, `0xe700c3`), Domain models (`0x94c4fe`, `trader-42b0a2`). | **Primary Alpha Engine:** No trade enters without an explicit, externally anchored fair-value estimate $\hat{p}_{\text{model}}$. |
| **M2** | **Passive Limit-Order Entry (`P1`)** | Makers beat takers by `5–53pp` across every long-shot band and hold flat 24h mark (`0%` to `-2%`) vs. taker `-8%` to `-24%`; `89.2%` of robust directional dollars are passive (`85ea4c0040`). | **Default Execution Layer:** Rest passive bids inside fair value; cross spread only on large stale-quote dislocations. |
| **M3** | **Bayesian Probability Shrinkage + Correlated Kelly (`P10`)** | Baker & McHale (2013) + MacLean et al. (2011); empirical winners size steeply with probability (`beta > 0`, median `+0.74` in `80a0013ffc`; largest single stake `2.6%` of cumulative cost in `85ea4c0040`). | **Risk & Sizing Core:** Shrink $\hat{p}_{\text{model}}$ toward $p_{\text{mkt}}$ (`w = 0.20–0.35`) + fractional Kelly (`0.15x–0.25x`) + cluster caps. |
| **M4** | **Fair-Value-Gated Exits & `>= 96¢` Capital Recycling** | Selectors lose money selling winners early (`0xab51c5` `-$101k` vs. hold), while `trader-08c288` & `trader-f2109c` successfully monetized intraday weather overshoots (`+115%` to `+133%`) and `>= 96¢` cash-outs. | **Exit Layer:** Hold by default; sell only when $p_{\text{bid}} \ge \hat{p}_{\text{shrunk}}(t) + \epsilon_{\text{exit}}$, or cash out at `>= 96¢` to recycle USDC. |
| **M5** | **Scheduled Pre-Catalyst Windows (`6h–30d`)** | `6–24h` before scheduled end is the best trade bucket (`+50% / +30%` unw., `+48% / +25%` weighted); Weather clusters inside final `24h`; pre-`end_date` deadline capitulation drove `64%–98%` of A3 PnL. | **Horizon & Timing Gate:** Focus strictly on `6h–30d` (or `0–24h` observable-state weather), strictly prior to scheduled `end_date`. |

---

## 4. Consolidated Archetype Map & Selection for Phase 4

| Consolidated Archetype | Cross-Run Mapping (`80a0013ffc` / `85ea4c0040`) | Replicated Exemplars | Observed Capacity (Concurrent) | Phase 4 Decision |
| :--- | :--- | :--- | :---: | :--- |
| **Weather Ensemble Ladder Specialist** | Arch 1 / A7 | `trader-08c288`, `trader-f2109c` (ORG), `0x2b2866`, `0x6f4682`, `0x6a8d17` | `$1k–$5k` (compresses to `5.5%` at `$188k` turnover) | **ADVANCE — Sleeve A (Primary Lab & Proof-of-Concept)** |
| **Crypto Volatility / Barrier-Tail Buyer** | — / A2 | `0xab51c5`, `0x530e6c`, `0xe700c3` (14 robust accounts, `$0.80M` PnL) | `$20k–$30k` (tickets `$8k–$10k`) | **ADVANCE — Sleeve B (Primary Scalable Sleeve; gated on quiet-regime replay)** |
| **Cross-Book Sharp-Odds Sports Underdog** | Arch 3 / P2 | `trader-e4cf6d`, `trader-4eeb9f` (ORG), `trader-9af893` (high variance; `0` large holders in `85ea4c0040`) | `$50k–$250k+` (unproven edge) | **CONDITIONAL — Sleeve C1 (Only with external Pinnacle/Betfair feed)** |
| **Pre-Deadline Capitulation Bidder** | — / A3 | 5-wallet single-operator cluster (`0xf1f06f`…`0xfd4263`; inactive since Apr 2026) | `$6k–$12k` | **CONDITIONAL — Sleeve C2 (Live late-2026 decay test required first)** |
| **Passive Penny-Tick Flipper** | — / A4 | 42 robust accounts (`0xee6712`, `0x99a18b`, `0x4ffe49`) | `$10k–$35k` (`0.7%` ROI at `$1.35M`) | **DEFER / ABSORB MECHANICS ONLY** (Execution layer absorbed into `FV-PTB`; standalone flipping is low-ROI MM) |
| **Concentrated Political / Cultural / Geopolitical Sniper** | Arch 2, 4, 5 / A1, A5, A6 | `trader-42b0a2`, `trader-306526`, `0x94c4fe`, `0x9524e6`, `0x81ca49` | `$2k–$50k+` | **REJECT FOR SYSTEMATIC MODEL** (Discretionary/private info; negative category base rates) |
| **Short-Dated Latency / In-Play / NegRisk Structural** | — / A8, A9, A10 | `0xa4f844`, `0x1b9a92`, `0x063aee` | `< $5k` (A8/A9) / `$40k–$56k` (A10) | **REJECT (Out of Scope per `plan.md` §3)** |

---

## 5. The Unexploited Novel Intersection

Across `2,478` combined wallets analyzed by both runs, **no observed account cleanly combines all four verified drivers of positive long-shot expectancy**:
- **Passive flippers (`A4`)** have disciplined passive execution (`90%–98%` maker) and small diversified stakes, **but zero fair-value selection skill** (losing `-95%` to `-100%` on everything left held and compressing to `0.7%` ROI at scale).
- **Domain & volatility holders (`A1`, `A2`, `A7`, `Arch 1–3`)** possess real fair-value edge, **but leak significant expectancy** by either crossing wide spreads as takers (`0x530e6c` `100%` taker; `trader-08c288` `81%` taker by USDC; `trader-42b0a2` `100%` taker), exiting winning holds prematurely (`0xab51c5` gave up `$101k` vs. hold), or concentrating correlated bets into single macro/weather regimes (`0xab51c5` `-71.4%` in `2026Q1`).

**Phase 4 Core Innovation:** Formalize **Fair-Value-Gated Passive Tail Bidding (`FV-PTB`)**—a unified, modular strategy architecture that pairs externally anchored fair-value engines (Weather ensembles, Crypto options/realized volatility touch models, and optionally sharp sportsbook consensus) with **passive-first limit execution**, **fair-value-gated exit / `96¢` recycling rules**, and **shrunken fractional Kelly sizing constrained by correlated-factor cluster caps**.
