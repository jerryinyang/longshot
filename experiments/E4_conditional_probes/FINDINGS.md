# E4 — Conditional probes: findings (as of 2026-12-03)

Shadow / simulation only. Tables in `results/`. Reproduce: see `README.md`.

## E4b — Sleeve C2 pre-deadline capitulation: historical tape replay

**Verdict: NO DEMONSTRATED EDGE after April 2026 — do not advance C2 to modeling.** Before April the three
independent reads (hit rate vs break-even, tape-CLV proxy, ROI) all lean positive without being conclusive;
after April all three sit at zero. That matches the decay seen in the 5-wallet operator cluster.

> Metric note (user instruction, 2026-12-03): ex-top-3-events / ex-top-3-weeks ROI is **not** used as a gate —
> long-shot PnL is concentrated in a few winners by design, so removing winners is mechanically negative. It is
> kept in the CSVs as a diagnostic only. Robustness is read from count-based hit edge (hit rate − break-even
> hit rate, two-way cluster bootstrap), bootstrap P(ROI>0), number of independent winning events, and CLV.

### Design (pre-declared before looking at outcomes)
- Universe: 7,807 resolved non-recurring, non-NegRisk binaries (politics, elections, geopolitics, culture, tech,
  finance/econ, other), Gamma volume ≥ 10k, scheduled `endDate` 2025-10-01 … 2026-11-30, at least 3 days old,
  still open at the decision time. Sports, esports, weather, crypto price targets and `recurring` excluded.
- Clock: scheduled `endDate` T only. Decision times τ = T−24h, T−18h, T−12h (first trigger wins, one entry per
  market-side). Trigger: cheap side's last-print price fell > 25% vs 24h earlier, price 3–20¢.
- Shadow bids at floor-cent of 0.90× / 0.75× / 0.50× the price at τ, kept only if 3¢ ≤ bid ≤ 15¢, $25 clip,
  resting τ → T−6h (baseline). Zero post-`endDate` fills in every variant. Maker fee 0. Hold to resolution.
- Fills: taker prints only — SELL of the token below the bid, or BUY of the complement above 1−bid
  (`through`, conservative baseline: we are last in queue). `touch` (at-or-through) is the optimistic bound.
- Prices come from the permanent trade tape (11.47M taker prints, 7,807/7,807 markets covered); fine-bucket
  `prices-history` only exists for the last ~75 days and was not used.
- Bootstrap: 2,000 draws, two-way clustered by Gamma event and settlement week.

### Results — triggered entries, baseline (cancel T−6h, `through` fills), all three bid rules pooled

| Period | Fills | Events | Weeks | Net ROI | 95% CI | P(ROI>0) | Hit | Break-even | Hit edge | Hit-edge 95% CI | P(edge>0) | Winning events (effective) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pre 2026-04 | 763 | 289 | 27 | +13.9% | −67.7% … +132.5% | 0.56 | 9.4% | 6.7% | **+2.8pp** | −2.1 … +9.0pp | 0.85 | 38 (17.4) |
| post 2026-04 | 736 | 222 | 36 | +10.8% | −68.0% … +130.6% | 0.53 | 7.2% | 6.5% | **+0.7pp** | −3.6 … +6.9pp | 0.59 | 24 (11.9) |

Tape-CLV **proxy** (last print after the fill vs fill price; never past the scheduled end; not a mid):

| Period | 1h CLV | 1h P(>0) | 1h coverage | 6h CLV | 6h relative | 6h 95% CI | 6h P(>0) | 6h coverage |
|---|---|---|---|---|---|---|---|---|
| pre 2026-04 | +0.69¢ | 0.79 | 80% | **+1.48¢** | +24.6% | −0.39 … +4.32¢ | 0.91 | 98% |
| post 2026-04 | −0.24¢ | 0.34 | 80% | **−0.10¢** | +1.0% | −1.70 … +2.28¢ | 0.40 | 97% |

24h horizon: 0% coverage by construction (bids rest only inside the last 24h before the scheduled end).

- **Decay.** Pre-April: hit edge +2.8pp and 6h proxy CLV +1.5¢, each ~85–91% likely positive. Post-April: +0.7pp
  and −0.1¢, each a coin flip. No single read is significant at 95%, but the three agree in sign and timing.
- **ROI alone is uninformative here**: both periods have CIs of roughly −68% … +130%. The dollar ROI is driven by
  which few events paid; the count-based and CLV reads are the usable evidence.
- **Adverse selection is large.** Hit rate of all posted bids vs. bids that filled (baseline):

  | Bid rule | Period | Posted | Fill rate | Hit, all posted | Hit, filled | Avg bid (break-even hit) |
  |---|---|---|---|---|---|---|
  | near 0.90× | pre | 499 | 67% | 12.4% | 10.1% | 7.2¢ |
  | near 0.90× | post | 415 | 76% | 13.2% | 8.2% | 7.0¢ |
  | mid 0.75× | pre | 511 | 56% | 15.4% | 9.8% | 6.9¢ |
  | mid 0.75× | post | 419 | 65% | 14.3% | 7.0% | 6.6¢ |
  | deep 0.50× | pre | 379 | 38% | 17.6% | 6.9% | 5.4¢ |
  | deep 0.50× | post | 317 | 47% | 15.7% | 5.3% | 5.1¢ |

  The deeper the bid, the worse the selection: the markets that never traded down to the bid are the ones that
  went on to win. Deep bids filled at roughly their break-even hit rate. This is a count-based result and
  does not depend on payoff outliers.
- **Trigger adds little.** Non-triggered controls (in band at T−24h, no 25% drop): ROI +8.1% pre, −13.5% post;
  hit edge +1.9pp pre, +3.6pp post (wide CIs). The 25%-drop trigger is not a clean separator.
- **By category** (baseline): finance/econ +21.0% (215 events), tech +191% (18 events), politics +5.7%,
  geopolitics +0.5%, culture −74%, elections −100%, other −100% (small-sample categories are noise).
- Capacity is tiny: ~1,500 fills at a $25 clip is ≈ $26k deployed over 14 months.

### Limits
- Tape-based fill proxy, not queue-aware books. `through` is conservative; `touch` is the optimistic bound.
- Trigger price is the last print, not an executable mid.
- "No definitive settlement event" cannot be observed historically; the only screen is price ≥ 3¢ and the market
  being open at τ. Some entries are bids into markets that were already effectively decided.
- The original 5-wallet operator's exact selection rule is unknown; this tests the stated thesis, not their book.

## E4b — live shadow (recorder)
9 qualifying markets live at deployment; 7 inside the 6–24h window; 0 triggered orders so far (needs 24h of own
snapshots to evaluate the drop). **Not yet measurable.** Given the historical result, this is a confirmation
run, not a reason to keep C2 open.

## E4a — Sleeve C1 sharp-consensus sports moneylines
- **Dislocation test: UNEXECUTED.** No public Pinnacle/Betfair feed; needs `ODDS_API_KEY` in
  `/srv/longshot-data/recorder.env`. No historical version is possible (no archived books or sharp odds).
- **Polymarket-side depth (preliminary — 4 snapshots, ~20 minutes, one day):** of 303 recorded pre-match
  moneylines (4h–7d to start), 87 had the long-shot ask in 15–25¢; median spread 11¢; median size at the best
  ask ≈ $4, at the best bid ≈ $3; ~3% of markets had ≥ $1k at the best level. Sports taker fee rate is 0.05
  (≈ 0.8¢ per share at 20¢). If this holds over 2–4 weeks it triggers the blueprint kill criterion
  (depth < $1k) on its own. Too little data to call yet.
