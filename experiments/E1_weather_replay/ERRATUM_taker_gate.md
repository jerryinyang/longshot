# E1 erratum — causal taker gate (2026-12-03)

`weather/sim.py` gated taker orders on the *future* 2-hour ask VWAP (`(t0, t0+2h]`) instead of the ask known at the
decision time (anti-regression rule 3). Fixed: every decision quantity (gate, band check, bin ranking, Kelly size)
now reads `c.ask` (last ask-side print with `ts <= t0`); execution reads prints after `t0` through a marketable limit
at `c.ask` + 2¢, and unfilled taker orders are kept as rows. Regression tests: `tests/test_weather_causal.py`
(both failed before the fix).

Re-run of the execution-mode comparison with the causal gate (`results/taker_gate_fix.csv`; other E1 result files
were not regenerated, so taker / hybrid rows elsewhere in `FINDINGS.md` and `results/` pre-date the fix):

| Mode | Fills | Taker orders sent / filled | ROI | 95% CI | P(ROI>0) | Hit edge (pp) |
|---|---|---|---|---|---|---|
| passive | 528 | – | -9.9% | -47.5% … +35.4% | 0.29 | +2.1% |
| hybrid | 531 | 36 / 30 | -10.3% | -46.0% … +33.0% | 0.29 | +2.1% |
| 100% taker | 162 | 210 / 162 | +14.6% | -73.8% … +126.5% | 0.55 | +2.2% |

With the causal gate the taker book has no statistically supported edge; the E1 verdict (not advancing) is unchanged.
