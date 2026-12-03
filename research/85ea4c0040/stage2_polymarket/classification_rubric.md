# Long-shot classification rubric (empirically calibrated)

Stage 2 deliverable 2. Implemented in `scripts/09_wallet_registry.py` (wallet histories),
`scripts/10_sample_wallets.py` (sampled trades) and `scripts/13_verify_priority.py`.

## Tier 1: trade / position level

### 1.1 Price bands
The provisional bands of the plan were kept, and calibration adds one finding that matters for
using them: **the economics change sign inside the long-shot range, and stratum-weighting shifts
pooled returns further negative.**

| Band | Entry price | Unweighted maker / taker (net fee) ROI | Stratum-weighted maker / taker (net fee) ROI | Reading |
|---|---|---|---|---|
| Sub-tick dust | < 0.5c | −43% / −96% | −56% / −97% | Lottery stubs; taker buying is almost pure loss |
| Ultra | 0.5c – 5c | −25% to −44% / −28% to −59% | −56% to −60% / −21% to −68% | Classic favourite-longshot bias |
| Core | 5c – 15c | −26% to −6% / −43% to −18% | −40% to −22% / −52% to −28% | Bias fades with price; negative once stratum-weighted |
| Near | 15c – 25c | +14% / +2% (CIs span zero) | +19% / −16% (CIs span zero) | Sign depends on structure and execution role |

Source: `tables/calib_band_role.csv` (2,804 markets / 2,292 events after the ex-ante ≥ 10,000
share-volume filter, event-cluster bootstrap). YES tokens, NO tokens and named outcomes are all
classified by their own price, symmetrically.

**Calibrated rule:** a position is a long-shot if its volume-weighted entry price is ≤ 0.25 and its
cost is ≥ $10. Bands are reported as *ultra* (≤ 5c), *core* (5–15c), *near* (15–25c).

### 1.2 Exit mode
| Mode | Definition (wallet histories) | Definition (trade sample) |
|---|---|---|
| Hold to resolution | realised PnL within 5% of cost of the hold counterfactual `size × (won − price)` | sold < 10% of shares bought |
| Profit exit on a loser ("swing") | token resolved to 0, cash recovered ≥ cost | — |
| Partial exit on a loser | token resolved to 0, some cash recovered, less than cost | sold 10–90% |
| Early exit on a winner | token resolved to 1, realised PnL below the hold counterfactual | — |
| Full exit | — | sold ≥ 90% |

The plan's "free-roll" (recover stake, ride the rest) is not separately identifiable from position
totals; it falls inside *early exit on a winner* and *partial exit*.

### 1.3 Exclusion filters and how much they remove
Shares are of long-shot positions ≥ $10 in the trade sample (`tables/sample_population_filters.csv`).

| Filter | Rule | Positions | Stake |
|---|---|---|---|
| Two-sided (market making, hedge, set arbitrage) | wallet also holds the complementary token of the same condition with cost ≥ 50% of this leg (computed *after* cross-status deduplication) | 18.0% | 25.6% |
| Inventory seller | sold more shares than bought on the token (inventory came from a split, mint or conversion) | 1.6% | 1.5% |
| Post-decision | more than half of the stake bought after the decision time | 7.5% | 10.1% |
| NegRisk bundle (wallet histories only) | ≥ 3 sibling legs in one NegRisk event on the same side with near-equal sizes, and summed entry prices ≥ 0.85 or the NO side | median 0% of a wallet's long-shot positions | |
| Late entry (wallet histories only) | first entry > 24h after the scheduled end date (`first_entry_at > end_ts + 86400`) | median 0.6–2.4% | |
| Dust | cost < $10 | applied before counting | |
| **Clean directional** | none of the above | **74.6%** | **66.5%** |

So about a third of long-shot dollars in raw fills are not directional tail risk. Two-sided holdings
are the largest source of false positives; post-decision buying is second.

**Grace-window (`0–24h` post-`end_date`) diagnostic.** Because `f_post_end` excludes entries > 24h
after `end_date` (allowing for scheduled-end timestamp drift on sports, weather, and daily markets),
`09_wallet_registry.py` also splits every wallet's clean long-shot book into strictly pre-`end_date`
(`first_entry_at <= end_ts`) versus inside the `0–24h` grace window (`tables/registry_grace_window_sensitivity.csv`).
Across the 715 qualifying sample-cohort wallets, 25.2% of cost falls in the `0–24h` grace window
with aggregate ROI **−20.3%** (worse than strictly pre-`end_date` **−7.1%**). Across robust
accounts, 11.0% of cost sits in the grace window (+35.3% ROI vs +36.8% strictly pre-`end_date`),
though deadline-harvester accounts (Archetype A3) concentrate 39–51% of cost there and are audited
separately.

**Post-decision fills are a distinct trade, not a cleaner long-shot.** In the sample their returns
are extreme in both directions and category-specific (`tables/ls_post_decision_category.csv`), with
intervals that span zero in most cells.

**Structural flag (priority wallets).** Paginated up to 50 pages (`max_pages=50`, `capped=0`) for all
173 priority wallets: ≥ 20 `CONVERSION` + `SPLIT` operations and ≥ 5 per 100 long-shot positions.
These wallets build cheap YES exposure through NegRisk conversions and ladders; their position-level
entry prices are not reliable and they are flagged (`20` of `173`; `10` of `81` robust) and excluded
from robust-directional base rates.

## Tier 2: account level

### 2.1 Qualification
All must hold (evaluated after cross-status `(CLOSED, OPEN)` position deduplication):
- ≥ 20 independent events with clean long-shot positions (events, not markets, so that many legs of
  one event count once);
- ≥ $2,000 clean long-shot cost;
- long-shot focus ≥ 10% of all resolved position cost;
- not flagged as market maker: two-sided share of all positions > 30%, or maker rebates + liquidity
  rewards > 25% of `max(|profile_pnl|, $1,000)` (with missing `profile_pnl` defaulting to `0` so the
  $1,000 floor applies cleanly), or > 150 fills per market traded;
- history not truncated by the pull cap (after the 400-page uncensoring pass on all 71 non-MM
  truncated wallets, only 2 non-MM wallets > 400k rows remain truncated).

### 2.2 Expectancy and luck adjustment
| Metric | Definition | Threshold |
|---|---|---|
| `ls_roi` | clean long-shot PnL / cost | reported |
| `roi_ex_top1`, `roi_ex_top3` | ROI after deleting the best one / three events | > 0 for *expectancy-ok* / *robust* |
| `p_roi_pos` | share of event-cluster bootstrap resamples with ROI > 0 | ≥ 0.80 |
| `win_z` | (wins − Σ price) / √Σ price(1 − price), one position per condition | reported; measures hold-to-resolution skill only |
| `quarters_pos` | share of calendar quarters with positive long-shot PnL | ≥ 0.5 over ≥ 3 quarters for *robust* |
| `active_vs_hold_pnl` | realised PnL minus hold counterfactual on actively exited positions | reported |
| `top_event_pnl_share` | best event's share of gross winning PnL | reported |

Labels: **expectancy-ok** = qualifies, `roi_ex_top1 > 0`, `p_roi_pos ≥ 0.80`.
**robust** = expectancy-ok, `roi_ex_top3 > 0`, ≥ 3 quarters, ≥ half of them profitable.
**robust directional** = robust and not structural (reported directly in `registry_base_rates.csv`).

Mark-to-market edge (the plan's CLV criterion) is measured for deep-dive wallets from 3-hour paths:
price 24 hours and 7 days after first entry relative to the wallet's entry VWAP. For tokens that
resolve inside the window this collapses to the outcome, so the 24-hour median and positive share
are the informative figures.

### 2.3 Size tiers
By clean long-shot cost: **L** > $200k, **M** $20k–$200k, **S** < $20k. Exit-adjusted peak
concurrent long-shot cost (deep dives, releasing exited capital at `s_last`) is the bankroll proxy.

### 2.4 What calibration changed relative to the plan
1. Price alone does not define a homogeneous class: below 10c the average buyer loses heavily;
   at 15–25c unweighted returns are near zero while stratum-weighted taker returns remain negative
   (−16%), and market structure decides.
2. Two-sided and post-decision filters matter in practice (a third of dollars); cross-status
   deduplication is mandatory before computing two-sided exposure; conversion-based exposure requires
   full paginated activity-feed screening to detect.
3. Hold-to-resolution skill (`win_z`) and realised expectancy are different things: most robust
   accounts earn through exits, and 18 of 71 robust directional accounts have `win_z` below zero.
4. Event-level independence breaks down when many distinct `event_id`s share a single macro/crypto
   shock in the same settlement week (see Archetype A2 fragility audit).
