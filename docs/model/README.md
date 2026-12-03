# Long-Shot Strategy — Consolidated Phase 3/4 Model Specification

> **Status:** Phase 3 Cross-Run Synthesis & Phase 4 Novel Model Theorization Complete  
> **Derived From:** Independent, forensically audited and remediated research runs [`80a0013ffc`](file://research/80a0013ffc/README.md) and [`85ea4c0040`](file://research/85ea4c0040/README.md), aligned with [plan.md](file://docs/research/plan.md).

---

## 1. Executive Summary

Consolidating `165` combined literature reviews (covering FLB/RFLB, prediction market microstructure, Kelly sizing under skew, and tail-risk options) and `2,478` combined Polymarket wallets + `12.46M` trade fills across two independent, bug-remediated research pipelines yields a clear verdict: **Conditional Advance**.

- **Generic long-shot buying fails:** Unselected long-shot buying loses heavily (`-37.0%` organic baseline in `80a0013ffc`; `-16.2%` cohort and `-28%` to `-97%` `< 10¢` takers in `85ea4c0040`). Outright NegRisk tails (`-32%` to `-90%`), `> 30d` lockups (`-31%` to `-51%`), recurring `crypto_updown` (`-31%` to `-40%`), blind Sports (`-37.5%` organic; zero large directional sports holders after uncensoring `69/71` truncated whales), and mechanical `2×` take-profit swings all fail once measurement artifacts are stripped out.
- **The Unexploited Novel Design — Fair-Value-Gated Passive Tail Bidding (`FV-PTB`):** Across both runs, passive flippers achieve strong execution (`5–53pp` maker–taker edge) but have zero selection skill, while domain/volatility holders possess genuine fair-value skill but leak edge via taker spread crossing, premature winner exits, or correlated-cluster over-betting. `FV-PTB` unifies **external fair-value engines**, **Bayesian log-odds shrinkage**, **passive-first limit execution**, **fair-value-gated exit + `96¢` capital recycling**, and **shrunken fractional Kelly with 3-tier correlated-cluster caps**.
- **Prioritized Sleeve Rollout:**
  1. **Sleeve A — Observable-State Weather Ladders *(Primary Lab & Proof-of-Concept)*:** Only niche independently replicated across both runs and both leaderboard & organic cohorts (`trader-08c288`, `trader-f2109c`, `0x2b2866`, `0x6f4682`). Serves as a high-frequency statistical test bed (`100–300+` daily events/month), strictly capped at `$2k–$5k` concurrent to avoid proven ROI compression (`0x6a8d17` at `5.5%`).
  2. **Sleeve B — Volatility-Anchored Crypto Barrier Tails *(Primary Scalable Sleeve — Conditional on Quiet-Regime Replay)*:** Sole broad category positive in both unweighted and stratum-weighted trade tables (`+29%` weighted in `10–25¢`), targeting `$15k–$30k` concurrent capacity—explicitly redesigned with `TOUCH` vs. `TERMINAL` pricing, `7¢–25¢` primary bands, and weekly asset-factor caps to remediate `2026Q3` concentration fragility.
  3. **Sleeve C — Conditional Probes *(Gated on Phase 5 Live Snapshots)*:** Cross-book sharp-consensus Sports moneylines (`C1`) and strictly pre-`end_date` capitulation bids (`C2`), both gated on live orderbook verification before modeling.

---

## 2. Document Index

| Document | Scope |
| :--- | :--- |
| [phase3_cross_run_synthesis.md](file://docs/model/phase3_cross_run_synthesis.md) | Blind cross-run reconciliation of `80a0013ffc` and `85ea4c0040`, resolution of apparent disagreements, unified Trap/Regime mechanism scorecard, consolidated archetype map, and advancement verdict. |
| [phase4_model_specification.md](file://docs/model/phase4_model_specification.md) | Full mathematical & algorithmic specification of the **`FV-PTB` Core Engine** (6 layers: structural gate, fair-value & log-odds shrinkage, passive-first execution, joint/fractional Kelly + 3-tier cluster caps, fair-value-gated exits & `96¢` recycling) and **Sleeves A, B, and C**. |
| [phase5_experimentation_blueprint.md](file://docs/model/phase5_experimentation_blueprint.md) | Live orderbook/midpoint recorder spec, sequenced Phase 5 experiments (`E1–E4`), mandatory statistical/measurement hygiene rules, Monte Carlo survival stress tests, and exploratory advancement bars. |

---

## 3. High-Level Roadmap Into Phase 5

```mermaid
flowchart LR
    S0["Step 0: Deploy Live<br/>Orderbook & Midpoint Recorder"] --> E1["E1: Weather Ensemble<br/>Replay + Shadow Test (Sleeve A)"]
    S0 --> E2["E2: Crypto Barrier<br/>All-Regime Vol Replay (Sleeve B)"]
    S0 --> E4["E4: Sharp Sports &<br/>Pre-Deadline Probes (Sleeve C)"]
    E1 --> E3["E3: Queue-Aware Execution,<br/>Exit Surface & MC Survival Sweep"]
    E2 --> E3
    E3 --> G["Phase 5 Advancement Review<br/>(Micro-Capital Pilot vs Pivot)"]
```
