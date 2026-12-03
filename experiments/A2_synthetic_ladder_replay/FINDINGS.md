# A2 — Synthetic long-shot ladder (sequential rolling of A1 legs)

**Verdict: NOT ADVANCING.** A ladder adds no expectancy to its legs, converts a small uncertain per-leg edge into a
slow, high-variance payoff, and needs more legs than the tape can supply inside a year for 3×–20× targets.
Simulation only. Numbers from `results/*.csv` via `scripts/render_track_a.py`. Code: `src/longshot/track_a/a2.py`.

## Leg pools (filled positions of the causal A1 replay)

| Pool | Period | Legs | Events | Leg win rate | Dollar ROI | Mean win multiple | Median leg fill | Median lock d | Legs for 3× | 10× | 20× |
|---|---|---|---|---|---|---|---|---|---|---|---|
| taker_all_tts | all | 1,122 | 311 | 98.2% | +2.04% | 1.042 | $43 | 17.3 | 27 | 57 | 74 |
| taker_all_tts | test | 449 | 149 | 99.6% | +4.26% | 1.042 | $49 | 16.3 | 27 | 56 | 72 |
| taker_tts<=30d | all | 882 | 272 | 98.2% | +2.10% | 1.035 | $46 | 12.3 | 32 | 67 | 87 |
| taker_tts<=7d | all | 319 | 163 | 98.1% | +1.95% | 1.030 | $54 | 4.3 | 37 | 78 | 101 |
| passive_tts<=7d | all | 715 | 328 | 97.2% | -0.52% | 1.029 | $202 | 4.8 | 39 | 82 | 106 |
| passive_all_tts | all | 2,190 | 488 | 95.6% | -0.74% | 1.045 | $111 | 21.1 | 25 | 52 | 68 |

A 95–97¢ leg multiplies the stake by about 1.03–1.045 when it wins, so a 3× payout needs roughly 25–40 consecutive
wins and 20× needs 68–106. The median leg fill is tens of dollars for taker legs: the ladder must stay a micro-stake.

## Ladders

`iid` = 10,000 ladders per k with legs drawn with replacement (pure arithmetic of the pool). `chrono` = a ladder
started every Monday that takes the first A1 fill after the previous leg became redeemable; ladders that run out of
history are **censored** and reported, not dropped. `Singles` = the same k legs at a flat stake (sum of leg ROIs).

| Pool | Period | k | iid P(complete) | iid payout if complete | iid EV per $ | (mean leg multiple)^k | Flat singles Σ ROI | Chrono ladders | Censored | Chrono P(complete), uncensored | Median days to complete |
|---|---|---|---|---|---|---|---|---|---|---|---|
| taker_all_tts | all | 10 | 83.7% | 1.50× | +25.7% | 1.25× | +22.9% | 88 | 33.0% | 94.9% | 248 |
| taker_all_tts | all | 25 | 63.9% | 2.76× | +76.3% | 1.76× | +57.4% | 88 | 96.6% | 0.0% | n/a |
| taker_all_tts | all | 45 | 43.7% | 6.24× | +173.1% | 2.78× | +103.2% | 88 | 96.6% | 0.0% | n/a |
| taker_all_tts | all | 75 | 26.1% | 21.23× | +453.4% | 5.48× | +172.1% | 88 | 96.6% | 0.0% | n/a |
| taker_tts<=7d | all | 10 | 83.4% | 1.35× | +12.2% | 1.11× | +10.8% | 79 | 30.4% | 100.0% | 80 |
| taker_tts<=7d | all | 25 | 62.1% | 2.10× | +30.3% | 1.31× | +26.9% | 79 | 49.4% | 100.0% | 198 |
| taker_tts<=7d | all | 45 | 42.4% | 3.81× | +61.3% | 1.62× | +48.5% | 79 | 75.9% | 100.0% | 380 |
| taker_tts<=7d | all | 75 | 24.6% | 9.25× | +128.0% | 2.23× | +80.8% | 79 | 100.0% | n/a | n/a |
| passive_tts<=7d | all | 25 | 49.2% | 2.03× | -0.2% | 1.00× | -0.4% | 79 | 44.3% | 97.7% | 316 |
| passive_tts<=7d | all | 45 | 27.7% | 3.54× | -1.8% | 0.99× | -0.7% | 79 | 92.4% | 83.3% | 532 |
| passive_all_tts | all | 25 | 33.5% | 3.00× | +0.2% | 0.97× | -3.5% | 94 | 93.6% | 0.0% | n/a |
| passive_all_tts | all | 45 | 13.2% | 7.25× | -4.4% | 0.94× | -6.2% | 94 | 93.6% | 0.0% | n/a |
| taker_all_tts | test | 45 | 81.3% | 6.41× | +421.0% | 5.25× | +169.0% | 39 | 100.0% | n/a | n/a |
| taker_all_tts | test | 75 | 71.2% | 22.23× | +1482.3% | 15.87× | +281.6% | 39 | 100.0% | n/a | n/a |

## Reading
1. **Ladder EV = compounded leg EV, nothing more.** The iid mean multiple matches (mean leg multiple)^k in every row.
   On the passive pools, whose legs have ≈ 0 or negative ROI, every ladder has EV ≤ 0 regardless of k.
2. **Positive skew is bought with a high failure rate.** On the best all-period pool (selective taker), a 45-leg
   ladder completes 43.7% of the time and pays
   6.24× when it does; 75 legs complete
   26.1% of the time for
   21.23×. The expected value per dollar
   (+173.1% at k = 45) rests entirely on the per-leg edge, whose
   all-period CI includes zero (see A1 findings).
3. **Calendar time kills the 3×–20× target.** Chronological 25-leg ladders on the all-horizon taker pool are
   96.6% censored (the tape ends first); even with ≤ 7-day legs a
   25-leg ladder that completes takes a median 198 days
   and a 45-leg one 380 days. Chronological completion
   rates among uncensored ladders are biased (busts are observed immediately while slow successes are the ones
   censored, so the uncensored set over-represents busts and fast completions) and must not be read as a win rate.
4. **Versus flat singles.** The same k legs at a flat stake earn the sum of leg ROIs with a small fraction of the
   variance; by the standard growth-optimality result (Stage 1, `parlay_math.md`) an all-in ladder is never
   growth-superior to fractional Kelly on the same legs.
5. **Correlated-combo module: not built.** Stage 2 found a joint-win lift over the product of marginals of a few
   percent at most among simultaneous 90¢+ favorites, native RFQ combos pay the taker fee with no public quote data,
   and packaged combo long-shots lost heavily (Stage 2 §3). There is no measured correlation edge larger than the vig.

## Limits
- Ladder stake assumed small relative to leg capacity (median leg fills are in the pool table).
- Leg pools inherit every limit of the A1 replay (tape-based fills, 2,808-market sample).
