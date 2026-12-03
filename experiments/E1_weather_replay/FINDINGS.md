# E1 — Sleeve A weather temperature ladders: historical replay findings (2026-12-03)

Simulation only. Tables in `results/`. Reproduce: `README.md`. Raw data: `research-server:/srv/longshot-data/e1/`.

## Verdict

**The replayable fair-value engine does not beat the Polymarket price, and the sleeve is not profitable in
replay. Sleeve A does not clear the advancement bars on historical evidence.**

This is a verdict on the engine that can be replayed historically — a deterministic GFS/ECMWF/ICON blend that is
16–40h stale at in-day decision times — not on the spec's engine (51/31-member ensembles + live METAR
nowcasting), which cannot be reconstructed before 2026-09-01 because no public ensemble archive exists. The
recorder is now capturing those inputs; only the prospective shadow run can test the spec engine.

> Metric note (user instruction, 2026-12-03): ex-top-3-events/weeks ROI is kept in the CSVs as a diagnostic only
> and is not a gate. Robustness is read from hit edge (hit rate − break-even), P(ROI>0), and winning-event count.

## Data
- Universe: 14,146 resolved highest-temperature ladders (2025-06 … 2026-12); 13,870 parsed. Excluded: 270 with no
  ICAO station (Hong Kong, Taipei CWA), 6 malformed, and 671 events in station groups with unreliable truth
  reconstruction (excluded from every table, winners and losers alike).
- **Subset used: first 3,500 events in `md5(event_id)` order** (outcome-blind, fixed before any ROI was seen);
  3,461 have model candidates. Matches the full universe on rule family, region mix (within ~1pp) and ladder
  volume (median 47.9k vs 48.4k shares). The full tape pull was still running (≈4,450 / 13,870 events) when
  this was written; re-running needs only `build cands` + `run_e1`.
- Truth: daily max rebuilt from IEM METAR agrees with Polymarket's resolved bin in 96.3–100% of events across
  the three rule regimes (Wunderground, NOAA, METAR-tenths from 2026-10-23). PnL always uses Polymarket's
  resolution.
- Clock: the rule's ex-ante local-day end (Gamma `endDate` is 12:00Z for every city and is **not** the
  measurement lock). Decision grid 42/30/18/15/12/9/6h before it; all cutoffs symmetric.
- Market side: trade tape only (mid/bid/ask are print-based proxies; 16% of rows dropped as stale).

## Results (Phase-4 defaults, fixed ex ante; 2,000-draw bootstrap clustered by city-date AND date|region)

### Calibration vs market (3,283 events, 206,271 bin×time rows)
| Probability | Brier | Brier skill vs mid | ΔBrier 95% CI |
|---|---|---|---|
| Polymarket tape mid | 0.0517 | — | — |
| EMOS only | 0.0819 | −0.584 | −0.0317 … −0.0286 |
| EMOS + intraday METAR conditioning | 0.0598 | −0.157 | −0.0093 … −0.0070 |
| Shrunk (w = 0.325, log-odds) | 0.0522 | −0.009 | −0.00085 … −0.00010 |

Worse than the market at every lead time and inside the 6–24¢ band. Intraday conditioning recovers most of the
gap but not all. Shrinking toward the market is still (slightly, significantly) worse than the market alone:
the model adds noise, not information.

### ROI, hold to resolution
| Run | Fills / events | Net ROI | 95% CI | P(ROI>0) | Hit edge | Hit-edge 95% CI |
|---|---|---|---|---|---|---|
| Hybrid (default) | 540 / 316 | −10.3% | −46% … +34% | 0.31 | +2.2pp | −3.3 … +8.9 |
| 100% passive | 528 / 312 | −9.9% | −48% … +35% | 0.29 | +2.1pp | −3.6 … +8.9 |
| 100% taker | 223 / 165 | +2.1% | −64% … +93% | 0.47 | +2.2pp | −6.2 … +12.6 |
| No liquidity gate | 12,292 / 3,129 | **−39.1%** | −48% … −30% | 0.00 | **−2.3pp** | −3.4 … −1.1 |

- Default run: 67 winning events; equal-weighted ROI is +18.9% while dollar-weighted is −10.3% — Kelly puts the
  largest stakes where the model disagrees most with the market, and those are the bets it loses.
- The only statistically clear result is the ungated universe: significantly negative on both ROI and hit edge.
- The 10k-share volume gate leaves 761 of 26,886 in-band rows (2.8%), so the gated sample is small.

### Adverse selection on passive bids
| | n | Avg bid | Win rate | Model said |
|---|---|---|---|---|
| Filled | 528 | 13.8¢ | 15.9% | 19.8% |
| Never filled | 186 | 15.5¢ | **38.2%** | 21.2% |

Bids fill when they are wrong. (Quotes refresh only on the decision grid, so this is likely overstated relative
to a system that re-quotes on every METAR — but the sign is unambiguous.)

### Tape-CLV proxy on fills (last print after the fill; not a mid)
1h −0.9¢ [−2.9, +1.6]; 6h +2.1¢ [−2.9, +7.9]; 24h unusable (1.9% coverage). Inconclusive.

### Exit policy (same 540 entries)
| Policy | Net ROI | 95% CI |
|---|---|---|
| Hold to resolution | −10.3% | −46% … +34% |
| Hold + 96¢ recycle | −9.2% | |
| Fair-value-gated overshoot | −3.9% | −22% … +17% |
| Blind 2× | −8.3% | −29% … +14% |

No policy is positive; differences are inside each other's intervals. `exit_policy_by_mode.csv` separates
SETTLEMENT_CASHOUT (≥ 0.85) from CONVEXITY_SWING (< 0.85).

### Capacity curve
| Sleeve bankroll | Net ROI | 95% CI | P(ROI>0) | USD fill ratio |
|---|---|---|---|---|
| $1k | +4.7% | −37% … +57% | 0.58 | 67% |
| $2.5k | −10.3% | −46% … +34% | 0.31 | 58% |
| $5k | −23.5% | −56% … +18% | 0.12 | 48% |
| $10k | −35.2% | −64% … +4% | 0.04 | 34% |

Monotone compression with size, consistent with the `0x6a8d17` observation. No size is distinguishable from
positive; at $10k it is close to significantly negative.

## Advancement bars (blueprint §4)
| Bar | Verdict |
|---|---|
| Calibration beats Polymarket mid (≥ 100 events) | **FAIL** (3,283 events; CI excludes zero on the wrong side) |
| Positive live 6h/24h CLV on fills | Not measurable historically; tape proxy inconclusive |
| Expectancy & robustness (hit-edge CI, P(ROI>0), winning events) | **Not shown** — P(ROI>0) = 0.31; ungated universe significantly negative |
| Parameter plateau | **FAIL** on a 36-point preview (1 of 36 cells positive; ROI −17% … +0.7%) |
| Monte Carlo survival | see E3 |

## Assumptions and limits
1. Engine is below spec (see Verdict): deterministic multi-model blend via Open-Meteo previous-runs, EMOS spread,
   walk-forward training. No historical 51/31-member ensembles are publicly archived before 2026-09-01.
2. Fill rule: volume through the bid counts in full, volume at the bid gets a 50% queue haircut, participation
   capped at 20% of tape volume. Verified on 105k transactions: taker NO-buys hit resting YES bids (83% of
   matched size; 80% of bid-side flow arrives via NO buys); no cross-bin conversion rows.
3. Fees: per-market schedule as reported today — 0 before March 2026, rate 0.01 after.
4. Two choices were made on agreement with resolutions over the full period, before ROI was examined: the
   station-reliability flag, and routine-only reports for US stations vs all reports elsewhere.
5. Exit size vs depth is not modelled; bankroll is static.
6. Own helper `weather.sim.kelly_joint_fast` (closed form) replaces the iterative `core.kelly_joint` in the
   simulator; unit-tested against it.

## What would change the verdict
A prospective shadow run on recorder data with the spec engine (live ensembles + METAR nowcast, re-quoting on
every observation). The historical result says the bar is high: the market already prices the public
deterministic forecasts, and unconditioned passive bids are adversely selected.

> **Erratum (2026-12-03):** the taker gate used future prints; fixed and re-run — see `ERRATUM_taker_gate.md`. Taker / hybrid rows above pre-date the fix.
