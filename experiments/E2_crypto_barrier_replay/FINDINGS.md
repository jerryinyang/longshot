# E2 — Sleeve B crypto barrier tails: all-regime replay findings (2026-12-03)

Simulation only. Tables in `results/`. Reproduce: `README.md`. Raw data: `research-server:/srv/longshot-data/e2/`.

## Verdict

**Hold Sleeve B; do not advance on this evidence.** Across the full universe and 79 settlement weeks the sleeve is
diversified but indistinguishable from zero edge: net ROI +3.4% [−17.1, +27.9], hit edge +0.14pp [−2.0, +2.5].
The volatility models do not beat the Polymarket price, the +28–38% `10–25¢` anchor from run `85ea4c0040` does
not replicate, and passive fills are adversely selected.

> Metric note (user instruction, 2026-12-03): ex-top-3-events/weeks ROI stays in the CSVs as a diagnostic only
> and is not a gate. Robustness is read from hit edge (hit rate − break-even), P(ROI>0), and winner breadth.

## Data
- Universe: 263,496 raw crypto markets (endDate 2025-06-01 … 2026-12-03) → **25,895 in scope** (19,656
  TERMINAL, 6,239 TOUCH). Excluded: 210,347 intraday recurrences, 26,035 NegRisk brackets, 397 non-Binance
  resolution sources, 225 up-or-down, ~600 other. No volume floor at pull time; the ≥ 10,000-share gate is
  applied at analysis.
- Parser validation: outcomes replicated from Binance reference data match Polymarket's resolution on **99.98%**
  (25,887 / 25,891). TOUCH windows start at listing, not the title date (title window: 96.5% agreement on a
  6,000-market sample; listing-effective window: 99.6% on that sample).
- Tape: 12,195,411 taker rows, 0 truncated, 0 errors. Panel: 861,882 decision snapshots on a 12h grid; 39,995
  pass every gate, across 79 settlement weeks.
- Clock: scheduled `endDate` only; 1–28d horizon; all cutoffs symmetric. Both sides (cheap YES and cheap NO)
  evaluated. Canonical event = asset × ISO settlement week; time cluster = settlement week.

## Results (model B3, hybrid, Phase-4 defaults, flat $100 stakes; 2,000-draw event × week bootstrap)
B1 and B2 land within ~2pp of B3 throughout.

| Cut | n | Net ROI | 95% CI | P(ROI>0) | Hit edge | Hit-edge 95% CI |
|---|---|---|---|---|---|---|
| **All** | 4,298 | +3.4% | −17.1 … +27.9 | 0.60 | +0.14pp | −2.0 … +2.5 |
| 2026Q1 (labelled "quiet") | 1,075 | +19.0% | −34.5 … +92.5 | 0.70 | +1.5pp | −4.0 … +8.2 |
| 2026Q3 (labelled "volatile") | 521 | +6.0% | −38.4 … +61.0 | 0.57 | +0.9pp | −3.4 … +4.9 |
| Other quarters | 2,702 | −3.6% | −24.2 … +19.7 | 0.35 | −0.5pp | −2.9 … +2.0 |
| TERMINAL | 2,636 | +6.0% | −22.1 … +37.0 | 0.63 | +0.3pp | −2.3 … +3.3 |
| TOUCH | 1,662 | −0.3% | −28.6 … +37.3 | 0.48 | −0.2pp | −3.2 … +3.3 |
| 2–5¢ | 97 | **−94%** | −100 … −65 | 0.00 | (1 win) | |
| 5–10¢ | 1,554 | +13.0% | −29.6 … +60.0 | 0.69 | +0.3pp | |
| 10–15¢ | 1,311 | −7.2% | −35.5 … +23.3 | 0.29 | −0.7pp | |
| 15–25¢ | 1,336 | +7.0% | −14.1 … +30.6 | 0.75 | +0.9pp | |
| 10–25¢ (aggregate) | 2,647 | +0.2% | −18.2 … +19.4 | 0.50 | +0.1pp | |

Winner breadth: 179 winning asset-weeks; top-3 share of winning PnL 10%.

### What the cuts say
- **The regime labels are wrong on realised vol.** BTC hourly realised vol was 51% in 2026Q1 (the highest in
  the sample) and 35% in 2026Q3 (second lowest). The genuinely quiet quarter, 2025Q3 (30%), is the sleeve's
  worst: −18% [−57, +34]. So the "quiet-regime" fragility question is answered against the sleeve where it can
  be read, though no single quarter is statistically distinguishable from zero.
- **Direction dominates everything.** Positions that win when the asset falls returned +34%; positions that win
  when it rises returned −27%. BTC went from ~107k to ~56k over the span. Any positive total is one realised
  bear path, not model skill.
- **Only clearly significant band result: `2–5¢` is a trap** (−94%, CI excludes zero) — the restricted ultra band
  should stay closed.
- **Horizon:** 1–2d +17%, 4–7d −8%, 7–14d −31%.

### Calibration vs Polymarket mid (79 weeks)
- Raw models: ΔBrier −0.0001 to −0.0004, P(better than mid) 0.34–0.42.
- Shrunk (w = 0.25): ΔBrier +0.0003 to +0.0004, CI includes zero.
- The mid is close to calibrated on its own (2–5¢ priced 3.25% vs realised 3.36%; 15–25¢ 19.7% vs 19.7%). The
  models are over-confident in both tails. Deciles of model/price: the bottom decile loses (TOUCH B2 −2.9pp
  [−4.1, −0.6]); the top deciles are unresolved.

### Adverse selection (clearest finding)
Filled passive bids hit 10.2% against a 10.8% break-even. Unfilled bids at the same model value hit 18.6% —
an edge of **+7.8pp [+2.1, +15.0]** that the fill rule never captures.

### Tape-CLV proxy on fills (not a mid)
1h −0.69pp [−0.98, −0.39]; 6h −0.68pp [−1.16, −0.19]; 24h −0.36pp [−1.29, +0.62]. Negative, but the 1h/6h
figures are partly mechanical (a trade-through fill implies a lower print right after).

### Execution, exits, baselines
- The taker override fires 1–3 times in 18 months, so hybrid ≡ passive at Phase-4 thresholds.
- No-model baselines: taker −0.1% [−43, +66]; passive join-bid −10.8% [−51, +51].
- Exits: hold +3.4%, 96¢ cash-out +3.2%, FV-overshoot +5.1% [−15, +29], mechanical 2× −4.2% [−17, +10].
- Sensitivities: no volume floor −7.9% (P(hit edge > 0) = 0.08); 7–25¢ band +4.2%; touch-fill rule +3.4%;
  linear pooling +2.8%.
- Plateau (36 cells of w × τ_maker): ROI −2.0% … +7.4%, every CI spans zero — flat at about zero, not a plateau
  of edge.

### Cluster-cap stress
- 2026Q1 drawdown: −29% to −60% uncapped Kelly → **−5% to −10% with a 3–4% weekly asset-factor cap**.
  Per-position and per-event caps alone do not help; the weekly factor cap is the control that works.
- Full-history max drawdown: −19% to −36% with the 4% weekly cap; −60% to −85% uncapped.
- Capped-Kelly paths end at 58%–105% of starting bankroll. The cap keeps only each week's first fills (ROI +15%
  [−27, +61]); that is not evidence of edge.

## Advancement bars (blueprint §4)
| Bar | Number | Verdict |
|---|---|---|
| Calibration beats mid (≥ 25 weeks) | 79 weeks; raw worse, shrunk CI includes 0 | **Not met** |
| Positive CLV on fills | tape proxy negative at 1h/6h; live CLV not measurable historically | **Not met** (proxy) |
| Expectancy & robustness | hit edge +0.14pp [−2.0, +2.5]; P(ROI>0) 0.60; 179 winning asset-weeks | **Not met** — diversified, ≈ zero |
| Parameter plateau | 36 cells, −2.0% … +7.4%, all CIs span 0 | **Not met** |
| Monte Carlo survival | see E3 | — |

## Assumptions and limits
- No historical books: bid/ask are the last hit-bid / lift-ask taker prints within 24h. The `D_min` depth gate
  cannot be enforced; capacity brake = 25% of forward hit-bid volume.
- Passive fill = strict trade-through within 12h; queue unknown; bids re-evaluated only on the 12h grid (a
  faster re-quoting system would be less adversely selected).
- Complement matching verified: taker feed has one row per transaction (0 duplicate hashes in 3,000); mapping
  taker rows into the bought token's price space counts both fill types exactly once.
- **B1 is flat DVOL, not a surface** — no public historical per-strike IV archive; no skew or term structure;
  alts use ETH-DVOL × realised-vol ratio. B2/B3 use iid Student-t(4) steps with ν fixed in advance. The
  recorder is now archiving the full Deribit surface for a proper B1 going forward.
- Fees per market from Gamma: 0 before ~March 2026, then rate 0.01 (999 markets at 0.25, exponent 2). Passive
  entries pay nothing; no rebates credited.

## What would change the verdict
(a) A surface-based B1 on recorder data showing calibration skill over the mid; (b) queue-aware fills showing
that faster re-quoting captures part of the +7.8pp left on unfilled bids; (c) a direction-neutral construction
that does not depend on the realised path of BTC.
