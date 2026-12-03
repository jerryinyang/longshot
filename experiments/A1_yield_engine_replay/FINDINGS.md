# A1 — Standalone almost-surebet yield engine: causal replay + left-tail stress MC

**Verdict: NOT ADVANCING (hold for live-book shadow evidence).** The ≥ 10% annualized-net-yield hurdle is not met
with statistical support. Simulation only — no order routing, keys or capital anywhere in this repo.
All numbers are read from `results/*.csv` by `scripts/render_track_a.py`.

## What was run
`src/longshot/track_a/replay.py` on the Cycle 1 tape (2,808 resolved markets, taker prints only), server-side.

- **Decide at t0** (daily 00:00 UTC grid) from prints with `ts < t0`: favorite side, bid/ask proxies (last taker print
  on each side), 72h price floor of the favorite token, cumulative share volume, distance to the *scheduled* clock,
  expected-yield gate. **Fill** only from prints with `ts > t0`. Unit tests: `tests/test_track_a_replay.py`.
- **Model A1 filter (ex ante):** no weather / crypto price markets; ≥ 24h before the scheduled clock; favorite never
  below 85¢ in the prior 72h; ≥ 10k shares traded (Gamma-native unit); price 90–99.5¢; expected annualized yield ≥ 10%
  using a train-only edge table (`results/a1_edge_table_train.csv`) and train-only median settlement lag per category.
- **Passive:** bid at min(bid+tick, ask−tick), alive 24h, filled only by taker flow printed **strictly through** the
  bid, 20% participation. **Taker:** marketable limit at ask(t0)+tick, alive 1h, 20% participation, fee r·p·(1−p).
- **Sizing:** ¼-Kelly capped at 1% per order, 2% per event, 10% per (scheduled week × category) cluster, 100% open, on
  a fixed $100k bankroll; capital released at realised resolution.
- `train` = orders before 2026-03-01 (edge table fitted there → in-sample), `test` = after (out-of-sample).
- CIs: two-way cluster bootstrap, canonical event × settlement week, 2,000 draws.

## Results

| Variant | Period | Orders | Fills | Share fill rate | Events | Cost | Avg px | Hit | Losing mkts | ROI net | 95% CI | P(>0) | Lock d | Settle-lag d | Yield on locked USDC | 95% CI | Bankroll return (ann.) | Utilization | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `A1_base_passive` | all | 8,015 | 2,190 | 7.7% | 488 | $564,319 | 0.957 | 95.0% | 31 | -0.74% | -5.50% … +2.83% | 0.41 | 28.6 | 2.1 | -9.5% | -73.6% … +37.4% | -2.3% | 24.3% | 11.6% |
| `A1_base_passive` | train | 4,109 | 1,307 | 8.7% | 259 | $323,928 | 0.957 | 93.2% | 20 | -2.62% | -10.82% … +2.60% | 0.22 | 31.1 | 2.6 | -30.7% | -148.6% … +30.6% | -6.1% | 19.8% | 11.6% |
| `A1_base_passive` | test | 3,906 | 883 | 6.7% | 240 | $240,391 | 0.956 | 97.3% | 11 | +1.78% | -3.45% … +4.75% | 0.84 | 25.2 | 1.4 | +25.7% | -54.1% … +74.1% | +5.7% | 22.0% | 3.6% |
| `A1_base_taker` | all | 10,801 | 1,122 | 1.3% | 311 | $133,585 | 0.961 | 98.0% | 11 | +2.04% | -3.09% … +4.17% | 0.86 | 23.1 | 1.4 | +32.2% | -48.7% … +74.5% | +1.6% | 5.0% | 1.1% |
| `A1_base_taker` | train | 6,026 | 673 | 1.3% | 173 | $74,682 | 0.963 | 96.5% | 9 | +0.29% | -8.44% … +3.91% | 0.64 | 24.0 | 1.9 | +4.4% | -140.0% … +70.1% | +0.2% | 3.8% | 1.1% |
| `A1_base_taker` | test | 4,775 | 449 | 1.2% | 149 | $58,903 | 0.958 | 99.9% | 2 | +4.26% | +3.47% … +5.11% | 1.00 | 22.0 | 0.8 | +70.7% | +45.9% … +119.7% | +3.3% | 4.7% | 0.0% |
| `A1_passive_touch50` | all | 7,769 | 2,413 | 8.2% | 493 | $577,563 | 0.956 | 95.0% | 31 | -0.66% | -5.50% … +2.85% | 0.40 | 29.0 | 2.1 | -8.4% | -72.7% … +34.7% | -2.1% | 25.1% | 11.4% |
| `A1_passive_excl_types` | all | 6,366 | 1,572 | 6.4% | 320 | $371,584 | 0.955 | 95.5% | 18 | +0.02% | -5.27% … +3.61% | 0.56 | 30.5 | 2.4 | +0.2% | -67.9% … +44.8% | +0.0% | 17.4% | 7.1% |
| `A1_passive_excl_types` | test | 2,955 | 592 | 5.4% | 152 | $148,473 | 0.953 | 98.8% | 5 | +3.70% | +0.50% … +5.63% | 0.98 | 28.2 | 2.1 | +47.9% | +6.8% … +83.6% | +7.3% | 15.2% | 1.0% |
| `A1_passive_tts<=30d` | all | 5,096 | 1,689 | 10.5% | 449 | $496,624 | 0.965 | 95.9% | 21 | -0.65% | -5.28% … +2.47% | 0.41 | 15.7 | 2.0 | -15.2% | -132.6% … +56.1% | -2.1% | 13.7% | 8.7% |
| `A1_passive_tts<=7d` | all | 1,819 | 715 | 15.6% | 328 | $275,430 | 0.972 | 96.7% | 11 | -0.52% | -6.65% … +2.67% | 0.48 | 6.0 | 1.9 | -31.7% | -411.8% … +171.1% | -0.9% | 3.0% | 3.7% |
| `A1_taker_tts<=30d` | all | 6,044 | 882 | 1.8% | 272 | $106,865 | 0.966 | 98.7% | 8 | +2.10% | -2.14% … +3.79% | 0.90 | 13.4 | 1.5 | +57.3% | -59.3% … +113.8% | +1.4% | 2.5% | 0.9% |
| `A1_taker_tts<=30d` | test | 3,094 | 398 | 1.7% | 136 | $50,010 | 0.963 | 99.9% | 1 | +3.69% | +2.71% … +4.80% | 1.00 | 13.1 | 0.9 | +102.7% | +72.1% … +159.5% | +2.4% | 2.4% | 0.0% |
| `A1_taker_tts<=7d` | all | 1,618 | 319 | 2.7% | 163 | $42,719 | 0.973 | 99.2% | 4 | +1.95% | -0.83% … +3.47% | 0.94 | 4.8 | 1.3 | +147.3% | -58.5% … +287.9% | +0.5% | 0.4% | 0.2% |
| `A1_passive_px<=0.98` | all | 6,626 | 1,667 | 7.0% | 400 | $434,744 | 0.946 | 93.7% | 30 | -0.92% | -7.87% … +3.40% | 0.40 | 33.8 | 2.4 | -9.9% | -86.0% … +37.7% | -2.2% | 22.1% | 11.0% |
| `A1_passive_no_hurdle` | all | 11,052 | 2,681 | 6.6% | 539 | $659,375 | 0.960 | 95.4% | 34 | -0.68% | -4.93% … +2.37% | 0.40 | 44.0 | 2.0 | -5.7% | -43.9% … +20.2% | -2.2% | 38.9% | 11.8% |
| `A0_unfiltered_passive` | all | 22,405 | 4,267 | 4.9% | 942 | $1,000,340 | 0.954 | 92.8% | 97 | -2.78% | -6.73% … +0.36% | 0.05 | 40.0 | 1.7 | -25.4% | -68.7% … +3.1% | -13.6% | 53.4% | 31.0% |
| `A0_unfiltered_taker` | all | 39,003 | 2,439 | 0.8% | 664 | $296,802 | 0.959 | 97.7% | 39 | +1.92% | -0.90% … +3.78% | 0.93 | 34.6 | 1.2 | +20.2% | -9.7% … +46.5% | +2.8% | 13.7% | 1.3% |

## Reading

1. **Passive entry is adversely selected.** With strictly-through fills, the base passive book bought at an average
   0.957 and won
   95.0% of shares: ROI
   -0.74%
   (CI -5.50% … +2.83%).
   A resting bid just inside the spread on a 95¢ favorite is hit when the price is falling through it. Counting
   at-touch flow at 50% does not change the picture
   (-0.66%). The Stage 2 fill-level table (C2 filter:
   positive) describes *all* historical buyers; it does not transfer to a new passive participant.
2. **Selective taker entry is positive but unproven and tiny.** All-period ROI
   +2.04%
   (CI -3.09% … +4.17%);
   train +0.29%, test
   +4.26%. The test half has only
   2 losing markets in
   149 events — its tight CI reflects a quiet left tail, not a
   demonstrated edge; the train half, with 9 losing markets, is flat.
3. **Capacity binds long before risk does.** Only 1.3% of wanted
   taker shares and 7.7% of wanted passive shares filled; average utilization
   of the $100k bankroll was 5.0% (taker) /
   24.3% (passive). (The replay sees a 2,808-market sample of the
   universe, so absolute opportunity count is understated by roughly the sampling fraction; the per-market fill rate is
   not.)
4. **The hurdle.** Yield on *locked* USDC for the taker book is
   +32.2% annualized, CI
   -48.7% … +74.5%
   — the point estimate clears 10% but the interval includes large negative yields. On the *bankroll* the realised
   annualized return is +1.6% (taker) and
   -2.3% (passive): below the ~4–5% USDC risk-free rate.
5. **The filter itself works** in the causal replay: the unfiltered passive book
   (-2.78%,
   97 losing markets, max drawdown
   31.0% of bankroll) is clearly worse than the filtered one
   (31 losing markets, max drawdown
   11.6%). Excluding price-path / measured-count market types on
   top helps mainly in the test half; the train half stays negative.
6. `ex-top-3-events` ROI is in `a1_summary.csv` as a diagnostic column only; for a 96%-hit book it removes the three
   largest *winning* events, which says nothing about the left tail, and it is not used for any decision here.

## Left-tail stress Monte Carlo (10,000 paths, 52 weeks)

`src/longshot/track_a/stress.py`: weekly opportunity sets block-bootstrapped from the replay; outcomes re-drawn with
upset probability = *m* × (the variant's realised upset rate), one-factor Gaussian copula inside each settlement
week × category cluster (ρ = 0.30 shown; ρ = 0 and 0.05 are in the CSV), re-entries in one event perfectly dependent.
`scale` multiplies every stake (4× = hypothetical 4× capacity). Columns per stress level: median 52-week return, 5th
percentile return, 95th percentile max drawdown, P(drawdown ≥ 50%), P(ruin).

| Variant | Period | Scale | 1×: median | p05 | DD p95 | P(DD≥50%) | P(ruin) | 2×: median | p05 | DD p95 | P(DD≥50%) | P(ruin) | 3×: median | p05 | DD p95 | P(DD≥50%) | P(ruin) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `A1_base_taker` | all | 1.0× | +1.9% | -0.9% | 2.6% | 0.0% | 0.00% | +0.2% | -3.5% | 4.4% | 0.0% | 0.00% | -1.5% | -5.8% | 6.3% | 0.0% | 0.00% |
| `A1_base_taker` | all | 4.0× | +7.9% | -3.9% | 10.3% | 0.0% | 0.00% | +0.8% | -13.8% | 17.1% | 0.0% | 0.00% | -6.0% | -22.0% | 23.6% | 0.0% | 0.00% |
| `A1_taker_ttsle30d` | all | 1.0× | +1.7% | -0.4% | 2.0% | 0.0% | 0.00% | +0.8% | -2.0% | 3.0% | 0.0% | 0.00% | -0.2% | -3.4% | 4.0% | 0.0% | 0.00% |
| `A1_base_passive` | all | 1.0× | -2.0% | -11.5% | 13.3% | 0.0% | 0.00% | -17.2% | -29.5% | 30.0% | 0.0% | 0.00% | -30.2% | -40.6% | 40.7% | 0.1% | 0.00% |
| `A1_base_passive` | all | 4.0× | -9.3% | -39.1% | 42.6% | 0.8% | 0.00% | -47.2% | -63.6% | 64.2% | 43.9% | 0.00% | -63.3% | -78.2% | 78.4% | 91.5% | 0.13% |
| `A1_passive_excl_types` | all | 1.0× | +0.2% | -7.2% | 9.1% | 0.0% | 0.00% | -9.1% | -19.0% | 19.6% | 0.0% | 0.00% | -17.7% | -29.2% | 29.4% | 0.0% | 0.00% |
| `A1_passive_excl_types` | all | 4.0× | -0.1% | -28.0% | 33.3% | 0.1% | 0.00% | -33.6% | -50.7% | 51.8% | 7.1% | 0.00% | -47.7% | -63.8% | 64.3% | 43.6% | 0.03% |

- **Survival is not the problem at realised sizing:** with the caps, no variant shows a meaningful probability of a
  50% drawdown or ruin at 1× scale, even at 3× the historical upset rate.
- **Return is the problem:** at realised sizing the median 52-week return of the taker book is
  +1.9%
  at 1×, +0.2%
  at 2× and -1.5%
  at 3× upsets. **A doubling of the upset rate erases the edge**; no all-period variant reaches the 10% hurdle at any
  stress level, and none beats the risk-free rate at 2×.
- Scaling stakes 4× does not rescue it (4× taker, 1× upsets:
  +7.9%)
  and makes the passive book dangerous (4× passive, 3× upsets: P(DD ≥ 50%)
  91.5%).
- Test-period stress rows are in the CSV but are **not** meaningful stress tests: the taker test book realised an upset
  ratio of 0.017 of implied, so 3× of almost nothing is
  still almost nothing.

## Limits
- Tape-based execution: no historical order book or queue. The live `books_favorites` recorder stream (started
  2026-12-03) is what can replace the bid/ask proxies and the strictly-through fill model with real depth.
- 2,808-market sample; several strata have < 30 losing markets, so left-tail estimates are wide.
- Fees are the market's recorded schedule; markets created before fees were enabled paid none. Under the current 0.05
  taker schedule the fee at 95¢ is about a quarter of a percent of stake — a large fraction of the measured edge.
- Holding rewards on eligible long-dated markets are not modelled (they would add to yield).
