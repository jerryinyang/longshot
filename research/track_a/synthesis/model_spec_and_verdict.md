# Track A — Phase 3/4 synthesis: Model A1 & A2 specifications, evidence map and verdict

Numbers are read from CSVs by `scripts/render_track_a.py`. Read-only research: nothing here routes orders.

## 1. Evidence map (literature → Stage 2 → replay)

| Stage 1 hypothesis | Stage 2 / Phase 5 result | Status |
|---|---|---|
| H-A1-1 ≥ 90¢ bands are underpriced | 90–99.5¢ fills: ROI +1.13% unweighted (CI incl. 0), +1.81% stratum-weighted (CI above 0); 80–85¢ negative | Supported, small |
| H-A1-2 maker − taker gap ≥ fee | Historical maker fills at 90–95¢ beat takers (+2.73% vs +1.51%), but a *new* passive bid in the causal replay is adversely selected (-0.74%) | Refuted for a new entrant |
| H-A1-3 raw ROI on long-dated favorites is time value | > 30d: ROI +2.76% over 48.3 lock days → yield 20.9% | Supported |
| H-A1-4 sign depends on domain | Weather -4.59%, crypto targets -2.30%; politics +2.40%, culture +2.63% | Supported |
| H-A1-5 settlement lag is a material cost | Lag is 1.4 of 17.5 lock days | Minor at population level; dominant for the post-outcome archetype |
| H-A1-6 left tail is filterable ex ante | Filter C2 removes 86.2% of 90¢+ loss dollars (91.6% out-of-sample) | Supported |
| H-A1-8 upsets cluster | Weekly upset-count variance 1.63× independent; same-day×category ρ = 0.018 | Supported, weak |
| H-A2-1 ladder EV = compounded leg EV | iid ladder multiple equals (mean leg multiple)^k in every row of `a2_ladders.csv` | Supported |
| H-A2-3 native combos carry heavy vig | Packaged combo YES buys under 5¢: ROI -81.2%; 15–30¢: -48.8% | Supported |
| H-A2-4/5 correlation edge > vig | Joint-win lift 1.015 (same day × category) | Not supported |

## 2. Model A1 — Standalone almost-surebet yield engine (specification as tested)

**Universe / ex-ante exclusion filters** (each applied identically to eventual winners and losers):
1. *Structure screen:* exclude weather and crypto price markets (optionally all `price_path` and `measured_count`
   market types — continuously observed processes).
2. *Oracle-clarity / timing screen:* enter only ≥ 24h **before** the scheduled clock (`gameStartTime` for sports,
   scheduled `endDate` otherwise). Never buy after the scheduled end: that window holds
   12.3% of the 90¢+ loss dollars plus most
   of the disputed-resolution losses (13.9%).
3. *Stability screen:* the favorite token must not have traded below 85¢ in the previous 72h (and must have traded).
4. *Liquidity floor:* ≥ 10,000 shares traded before entry (Gamma-native share unit).
5. *Price band:* 90¢–99.5¢. Never 80–85¢ (negative on both weightings).
6. *Lock-up ceiling (optional):* scheduled clock ≤ 30 days away.

**Entry gate:** expected annualized net yield ≥ 10%, where expected ROI = band edge (train-only table, shrunk to the
pooled edge) − taker fee, and expected lock = days to the scheduled clock + the category's median settlement lag.

**Execution:** selective taker (marketable limit at the ask known at decision time + 1 tick). Passive bidding is *not*
part of the specification after the replay showed adverse selection.

**Sizing:** λ·Kelly with λ = 0.25, capped at 1% of bankroll per order, 2% per event, 10% per (scheduled week ×
category) cluster and 100% total open; 35% drawdown brake (stakes halved) as in Cycle 1.

**Evaluation gates:** (i) annualized net yield on locked USDC ≥ 10% with a two-way-clustered CI above the 4–5%
risk-free rate; (ii) bankroll-level return above risk-free after utilization; (iii) survival at 2× and 3× upset rates
(P(DD ≥ 50%) < 10%, P(ruin) < 1%); (iv) hit edge and CLV versus recorded mid in the live shadow.

**Result against the gates** (`experiments/A1_yield_engine_replay/FINDINGS.md`): (i) taker yield on locked capital
+32.2% with CI
-48.7% … +74.5% — **fail** (CI not above
risk-free); (ii) bankroll return +1.6% at
5.0% utilization — **fail**; (iii) survival — **pass** at realised sizing;
return turns ≈ 0 at 2× upsets; (iv) pending live recorder data.

## 3. Model A2 — Synthetic long-shot parlay engine (specification as tested)

Ring-fenced micro-bankroll rolled all-in through k consecutive Model A1 legs, re-staked only when the previous leg is
redeemable; ladder stopped at k legs or at the first loss. No native combos. Correlated-combo module: omitted (no
measured correlation edge above the vig).

**Result** (`experiments/A2_synthetic_ladder_replay/FINDINGS.md`): ladder EV equals compounded leg EV; reaching 3×
needs 27 consecutive wins on the taker pool and 20× needs
74; a 45-leg ladder completes
43.7% of the time for
6.24×. The plan's k ∈ [10, 25] range pays only
1.50×–2.76×
on 95–97¢ legs — not a long-shot payoff. **A2 does not advance:** it cannot be better than A1's legs, and A1's
legs are unproven.

## 4. Verdict

- **A1: HOLD / not advancing to any capital decision.** A real but small favorite premium exists at 90¢+ in
  discrete-event markets, and most of the left tail is avoidable ex ante. But a new participant cannot harvest it
  passively (adverse selection), the taker version is statistically unproven over the full sample, capacity is a
  few percent of a $100k bankroll, and a 2× upset rate erases it.
- **A2: KILL as specified.** Ladders are an inferior wrapper around the same legs; native combo long-shots are
  heavily negative.
- **What would change this:** 4–6 weeks of `books_favorites` + `resolution` recorder data showing (a) real resting
  depth at the ask for filtered favorites, (b) mid-based CLV ≥ 0 after entry, (c) settlement lags in line with the
  historical medians; and a larger left-tail sample (full-universe pull of filtered 90¢+ markets) to tighten the
  upset-rate CI.
