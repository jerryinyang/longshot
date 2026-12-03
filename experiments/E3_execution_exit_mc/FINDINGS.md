# E3 — Shared-core robustness sweeps + correlated-cluster Monte Carlo survival (2026-12-03)

Simulation only. Tables in `results/`. Run: `.venv/bin/python experiments/E3_execution_exit_mc/run_e3.py` on
`research-server` (needs the E1/E2 caches). Engine: `src/longshot/mc.py`; sweeps call each sleeve's `simulate()`.

## Verdict

- **The parameter surface is flat in both sleeves — no setting creates edge that the defaults lack.** Weather is
  flat-negative (2 of 72 cells positive); crypto is flat mildly-positive (71 of 72 cells positive) but no cell
  reaches P(ROI>0) ≥ 0.8 and no cell's CI excludes zero. Cells share the same underlying bets, so 71/72 is one
  observation repeated, not 71 confirmations.
- **Survival bar: crypto and combined pass at every λ; weather fails at λ ≥ 0.20.** Ruin probability is 0 in
  every configuration. Survival comes from the caps, not from edge — a zero-edge book also passes.
- Scope: every number here is a **historical tape replay** (trade-through fill proxy). The queue-aware versions
  on recorded books (`longshot.shadow`) need weeks of recorder data. Weather uses E1's 25% outcome-blind subset.

> Metric note (user instruction, 2026-12-03): ex-top-3 ROI is a CSV diagnostic only. Plateau and robustness are
> read from ROI CI, P(ROI>0), and count-based hit edge (hit rate − break-even hit rate).

## 1. Shrinkage weight w and pooling (Kelly-sized, caps on, hold to resolution)

| Sleeve | Pool | w = 0.15 | 0.20 | 0.25 | 0.30 | 0.35 | 0.50 |
|---|---|---|---|---|---|---|---|
| Weather ROI | log-odds | −8.2% | −11.2% | −7.9% | −8.7% | −8.3% | −10.4% |
| Weather ROI | linear | −9.4% | −8.3% | −6.1% | −6.2% | −3.5% | −2.4% |
| Crypto ROI | log-odds | +14.9% | +15.1% | +15.3% | +16.1% | +15.2% | +12.9% |
| Crypto ROI | linear | +15.2% | +17.4% | +18.1% | +16.6% | +17.7% | +11.0% |

Every CI is roughly ±40pp wide (weather ≈ −45 … +37; crypto ≈ −27 … +63). Hit edge is +2.1 to +3.1pp in every
weather cell and +1.5 to +2.9pp in every crypto cell, with P(edge>0) 0.71–0.87. w does not matter within the
range; linear pooling is marginally ahead of log-odds in both sleeves, well inside noise.

## 2. Execution mode

| Sleeve | Passive | Hybrid Δ3pp | Hybrid Δ4pp | Hybrid Δ6pp | 100% taker |
|---|---|---|---|---|---|
| Weather ROI (fills) | −9.9% (528) | −9.1% (554) | −8.5% (547) | −10.3% (540) | +2.1% (223) |
| Crypto ROI (fills) | +15.3% (844) | +15.3% (845) | +15.3% (845) | +15.3% (844) | n/a (2 fills) |

- The selective taker override almost never fires at Phase-4 thresholds (crypto: ≤ 1 extra fill; weather: 12–26),
  so **hybrid ≡ passive**. The hybrid design is untested in practice, not validated.
- Adverse selection on passive fills (from E1/E2): weather filled 15.9% win vs 38.2% unfilled; crypto filled
  10.2% vs 18.6% unfilled. This is the dominant execution finding of Phase 5.
- Weather 100% taker is the only non-negative weather cell, on 223 fills with a CI of −64 … +93.

## 3. Exit-policy surface (same entries per sleeve)

| Policy | Weather ROI | Weather 95% CI | Crypto ROI | Crypto 95% CI |
|---|---|---|---|---|
| Hold to resolution | −10.3% | −46 … +34 | +15.3% | −27 … +61 |
| + 96¢ recycle | −9.2% | −45 … +35 | +14.4% | −27 … +60 |
| FV overshoot ε = 2pp | −3.7% | −21 … +16 | +10.8% | −28 … +56 |
| FV overshoot ε = 3pp | −3.3% | −21 … +17 | +14.8% | −25 … +60 |
| FV overshoot ε = 5pp | −4.9% | −25 … +18 | +14.5% | −26 … +60 |
| Mechanical 2× | −8.3% | −29 … +14 | +5.9% | −25 … +42 |

Exit-mode taxonomy (fills, ROI on those fills) at ε = 3pp:

| Sleeve | HOLD_TO_RESOLUTION | SETTLEMENT_CASHOUT (≥ 0.85) | CONVEXITY_SWING (< 0.85) |
|---|---|---|---|
| Weather | 247, −100% | 4, +550% | 289, +84% |
| Crypto | 729, −72% | 89, +583% | 52, +48% |

- Weather: fair-value-gated exits halve the variance (CI width ≈ 38pp vs 80pp) and move the point estimate from
  −10% to −3%, by converting 289 would-be positions into pre-certainty swings. Still not positive.
- Crypto: hold is best; mechanical 2× costs ~9pp by selling winners early, consistent with the Phase 3 finding.
  FV-gated exits are roughly neutral.
- No exit policy changes the sign of either sleeve.

## 4. Plateau map — w × τ_maker × λ (72 cells per sleeve)

| | Weather | Crypto |
|---|---|---|
| Cells with ROI > 0 | 2 | 71 |
| Cells with hit edge > 0 | 72 | 72 |
| Cells with P(ROI>0) ≥ 0.8 | 0 | 0 |
| Cells whose 95% CI excludes 0 | 0 | 0 |
| ROI min / median / max | −17.9% / −10.9% / +1.5% | −1.5% / +9.9% / +18.9% |
| Median hit edge | +2.1pp | +1.9pp |

Weather shows positive hit edge with negative dollar ROI in every cell: Kelly sizing places the largest stakes
where the model disagrees most with the market, and those are the bets that lose (E1: equal-weighted ROI +19%,
dollar-weighted −10%). The sizing signal is anti-informative on this engine.

Crypto caveat: Kelly-sized with caps the sleeve shows +15% vs +3.4% at flat $100 stakes over all 4,298 fills
(E2). The gap is the weekly 4% cap admitting only each week's earliest fills. Treat +3.4% as the unbiased
read of selection skill and +15% as the as-specified strategy's realised path.

## 5. Monte Carlo bankroll survival — 10,000 paths × 52 weeks, weeks sampled jointly

Weeks are resampled as whole units across all sleeves (stationary block bootstrap, mean block 4 weeks), never
i.i.d. bets. Drawdown brake on (stakes halved while drawdown ≥ 35%). Ruin = bankroll ≤ 10% of start.
Bar: P(drawdown ≥ 50%) < 10% and P(ruin) < 1%.

### Empirical engine (realised weekly returns)

| Portfolio | λ | P(DD ≥ 50%) | P(DD ≥ 35%) | P(ruin) | Median DD | 95th-pct DD | Final bankroll p5 / median / p95 | Bar |
|---|---|---|---|---|---|---|---|---|
| Weather | 0.10 | 1.9% | 41.8% | 0 | 32% | 47% | 0.56 / 0.84 / 1.48 | pass |
| Weather | 0.15 | 9.3% | 61.9% | 0 | 39% | 53% | 0.50 / 0.72 / 1.34 | pass (marginal) |
| Weather | 0.20 | **14.7%** | 70.1% | 0 | 41% | 55% | 0.47 / 0.68 / 1.25 | **fail** |
| Weather | 0.25 | **17.8%** | 74.5% | 0 | 42% | 56% | 0.46 / 0.65 / 1.17 | **fail** |
| Weather | 0.33 | **19.7%** | 76.7% | 0 | 43% | 57% | 0.46 / 0.64 / 1.12 | **fail** |
| Crypto | 0.10 | 0.03% | 14.5% | 0 | 24% | 40% | 0.67 / 1.13 / 1.94 | pass |
| Crypto | 0.15 | 0.02% | 10.8% | 0 | 23% | 39% | 0.73 / 1.29 / 2.27 | pass |
| Crypto | 0.20 | 0.03% | 8.3% | 0 | 22% | 38% | 0.77 / 1.34 / 2.34 | pass |
| Crypto | 0.25 | 0.04% | 9.7% | 0 | 23% | 38% | 0.76 / 1.33 / 2.35 | pass |
| Crypto | 0.33 | 0.18% | 22.2% | 0 | 27% | 42% | 0.66 / 1.18 / 2.18 | pass |
| Combined | 0.10 | 0.02% | 8.1% | 0 | 21% | 37% | 0.71 / 1.11 / 1.77 | pass |
| Combined | 0.20 | 0.02% | 5.3% | 0 | 20% | 35% | 0.78 / 1.27 / 2.07 | pass |
| Combined | 0.33 | 0.07% | 16.8% | 0 | 25% | 40% | 0.67 / 1.13 / 1.95 | pass |

- Weather's median path loses 16–36% of the sleeve bankroll in a year at every λ — it survives, it does not earn.
- Crypto: the Kelly fraction plateau is λ ≈ 0.15–0.25; λ = 0.33 is visibly worse on every statistic.
- A typical year carries a 20–27% drawdown even in the passing configurations (95th percentile 35–42%).
- "Combined" = one ring-fenced bankroll shared 11% weather / 89% crypto (their sizing bankrolls $2.5k / $20k).

### Parametric engine (outcomes re-drawn; λ = 0.20 shown, all 135 cells pass)
Outcomes are redrawn with exact mutual exclusivity inside a ladder, comonotone nesting inside an asset-week
strike strip (up and down strikes at opposite ends), a common factor per region-date / per week with
correlation ρ, and an edge haircut κ (1 = model is right, 0 = market price is right).

| Portfolio | κ | P(DD ≥ 50%) at ρ = 0 / 0.3 / 0.6 | 95th-pct DD (ρ = 0.6) | Median final (ρ = 0.3) |
|---|---|---|---|---|
| Weather | 1.0 | 0% / 0% / 0% | 24% | 4.27× |
| Weather | 0.5 | 0.02% / 0.04% / 0.06% | 37% | 1.96× |
| Weather | 0.0 | 4.2% / 4.6% / 5.0% | 50% | 0.90× |
| Crypto | 1.0 | 0.02% / 0.01% / 0.06% | 40% | 1.65× |
| Crypto | 0.5 | 0.27% / 0.30% / 0.55% | 44% | 1.22× |
| Crypto | 0.0 | 1.6% / 2.1% / 3.1% | 48% | 0.90× |
| Combined | 1.0 | 0% / 0% / 0% | 34% | 1.79× |
| Combined | 0.5 | 0.01% / 0.02% / 0.10% | 41% | 1.30× |
| Combined | 0.0 | 0.4% / 0.5% / 1.1% | 46% | 0.92× |

- Cluster correlation raises tail drawdown only modestly (ρ 0 → 0.6 roughly doubles P(DD ≥ 50%) from a small
  base) because the 3-tier caps bound each cluster's stake. The caps do their job.
- **κ = 1 for weather (median 4.27×) is what the model believes; the empirical engine (median 0.68×) is what
  happened.** That gap is the calibration failure from E1 expressed in bankroll terms. The κ = 0 row is the
  honest planning case for both sleeves on current evidence: lose ~10% a year to fees and selection, with a
  ≤ 5% chance of a 50% drawdown.

## Limits
- Tape fill proxy throughout; no queue position; no live CLV.
- Weather weekly returns come from a 25% event subset, so weekly exposure and variance of a full deployment are
  understated; re-run after the full tape pull.
- 59 (weather) / 79 (crypto) historical weeks are the whole resampling pool; one bear path for crypto.
- Sweeps were not used to re-tune anything; Phase-4 defaults remain the reference.
