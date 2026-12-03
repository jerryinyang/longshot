# Run-level cross-stage synthesis

Maps the Stage 1 mechanisms (`stage1_literature/mechanism_taxonomy.md`, 133 deduplicated unique
sources) onto the Stage 2 evidence (`stage2_polymarket/population_findings.md`,
`candidate_registry.md`, `archetype_catalog.md`) and answers the plan's advancement question.
Candidate model directions are in `candidate_model_theses.md`.

## 1. Answer to the advancement check

**Do credible positive-expectancy long-shot pockets with a repeatable mechanism exist on Polymarket?
Yes, but they are narrower, smaller, and more fragile than raw leaderboard or unweighted summaries
suggest.**

- Buying cheap contracts as such is a losing trade. Sampled taker buys below 10c lost 28–96%
  unweighted (21–97% stratum-weighted) held to resolution; 715 qualifying outcome-agnostic
  long-shot accounts lost **10.4% of $76.0M** (996 cohort accounts lost **16.2% of $104.0M**);
  the larger the account, the worse the result.
- After deduplicating cross-status position overlaps, uncensoring 69 of 71 previously truncated
  non-MM wallets, and removing structural conversion accounts under full paginated screening,
  **8.7% of qualifying outcome-agnostic accounts (62 of 715; 71 of 855 overall)** are robust
  directional (down from 9.5% pre-structural).
- Those 71 accounts split into two families. **Flippers** (42 accounts, hold ≤ 25%) provide
  passive tick-level liquidity at 1–3c and resell at 1.1–1.5×; they have no ability to pick
  winners. **Holders** (21 accounts, hold > 50%) pick winners well above price in specific domains
  and earn most of the dollars ($1.15M of $2.10M).
- **Capacity is empirically bounded—not a truncation artefact.** Uncensoring 69 of 71 high-activity
  non-MM accounts revealed that 51 were two-sided market makers and 13 had < 10% long-shot focus;
  only 3 reached robust directional, none earned > $10.3k long-shot PnL, and zero large-scale
  directional sports holders survived. Exit-adjusted peak concurrent long-shot exposure across the
  33 robust directional deep dives is **$0.6k–$64.8k** (median **$8.1k**).

This clears the plan's exploratory bar for three targeted directions—each with explicit fragility
and capacity caveats—and fails it decisively for generic long-shot buying.

## 2. Mechanism-by-mechanism map

### Traps

| # | Mechanism (Stage 1) | Stage 2 evidence | Verdict |
|---|---|---|---|
| T1 | Cheap-contract buying at the ask | Takers −28% to −96% below 10c unweighted (−21% to −97% weighted); 24h mark −7.5% unw. / −23.6% weighted | **Confirmed** |
| T2 | Long-dated long-shots | > 30 days to scheduled end: −31% maker, −45% taker unweighted (−31% / −51% weighted); path snapshots 30d out mixed | **Confirmed in trades only** |
| T3 | Dramatic YES contracts (politics, geopolitics, culture, tech) | Elections −37/−73%, politics −21/−48%, tech −39/−54%, culture −27/−20%, geopolitics −18/−46% (similarly negative weighted) | **Confirmed.** Non-recurring crypto is the sole broad exception |
| T4 | Many-outcome tails | NegRisk −32% to −77% unweighted (−20% to −90% weighted) in every band; binary 15–25c +29% unw. / +12% weighted | **Confirmed**, the cleanest structural split |
| T5 | Last-minute cheap tokens | < 6h to scheduled end: taker −30% unw. / −43% weighted (CI strictly negative); esports −35% | **Confirmed for takers.** Passive bidders profit in some niches (A3, A9) |
| T7 | Tail insurance premia | Not tested directly | — |
| T8 | Chasing a spike | Population takers drift −5% to −8% unw. (−22% to −24% weighted) in 6–24h; only two tiny S-tier informed wallets profit buying strength | **Confirmed on average** |
| T10 | Over-betting | Losing accounts: largest stake 7.5–8.0% of cumulative cost; robust directional 2.6%; cohort ROI falls monotonically from −8.2% ($10–100) to −26.6% (> $10k) | **Confirmed** |
| T11 | Costs at the extreme | Maker–taker gap of 5–53 points across long-shot bands; spread dominates explicit fee | **Confirmed** |
| T12 | Illusory volume / stale prints | Path prices in thin books overstate returns; a third of raw long-shot dollars is non-directional; post-decision/dust prints had inflated MFE above 50% | **Confirmed as a measurement hazard** |

### Candidate positive regimes

| # | Mechanism (Stage 1) | Stage 2 population evidence | Stage 2 account evidence | Verdict |
|---|---|---|---|---|
| P1 | Passive entry | Makers beat takers in every band, still negative < 10c; 24h mark flat (0% unw. / −2% weighted) vs taker −8% / −24% | Robust directional 89.2% passive vs 42.7% in sampled trades | **Necessary, not sufficient** |
| P2 | Two-outcome head-to-head sports | Moneyline 15–25c +11.4% unw. / +1.9% weighted (−56% to +99%); sports maker +13% / +17%, taker −25% / −30% | **Zero large directional sports holders even after uncensoring 69/71 truncated accounts**; 6 robust sports-top-cat accounts are generalist flippers (median ROI 11.6%); cohort −13.4% | **Weak / unconfirmed at account level** |
| P3 | Short-horizon weather ladders | +97% maker / +87% taker unweighted, **collapsing to +6.9% / −6.4% stratum-weighted**; paths +84% 1d out | 7 robust accounts (median ROI 37%, hold 72%); S-tier specialists earn 115–124%, but newly uncensored M-tier `0x6a8d17` ($188k, 4,016 events) drops to **5.5% ROI (Z 0.06)**; cohort −7.3% | **Supported at tiny scale only; severe capacity cliff** |
| P4 | Cheap NO | Unweighted trades NO > YES by 13–19 points; **stratum-weighted trades reverse** (maker NO −23% vs YES −8%); paths flat; cohort reversed (NO −21% vs YES −12%) | No account built purely on cheap NO | **Unresolved / rejected as a standalone rule** |
| P5 | Stale quotes vs external fair value | — | A8 (5-min crypto), A2 (crypto barriers vs vol), A7 (weather vs observations) | **Supported as the common thread of holders** |
| P6 | Under-reaction then momentum | No aggregate positive drift after buys | A6: two small wallets ($2–3k concurrent), 24h mark +13% and +137% | **Exists for informed accounts only** |
| P7 | Scheduled noisy catalysts | 6–24h to scheduled end best bucket: +50% maker / +30% taker unweighted (+48% / +25% weighted, weighted CI spans zero) | A1 enters days before votes; A3 hours before deadlines | **Supported as a timing filter** |
| P8 | Unscheduled "by date" events | Geopolitics negative at resolution | A5 profits only via active exits; top-heavy | **Not a hold strategy** |
| P9 | Skilled minority | 9.0% of qualifying sample accounts with Z > 2 (2.3% expected) | 32 of 71 robust directional accounts with Z > 2 | **Supported** |
| P11 | Early exit adds EV only under specific conditions | Mechanical 2× take-profit loses in paths; **strictly pre-decision non-dust SELL-side 2× touch is 31–49% (strictly < 50% in every band for both makers and takers)** | Flippers earn from **1.1–1.5×** tick-spread capture (hold ROI −95% to −100%); selectors lose selling winners early | **Confirmed:** no >50% 2× martingale violation; exits work only as small tick-spread capture from passive entry |
| P12 | Thin, neglected markets | Worst returns in smallest volume tiers (−36% to −54% below 30k; −41% to −66% weighted) | — | **Rejected** |
| P-new | **Volatility under-pricing in crypto barrier markets** | `crypto_other` +67% / +78% unweighted and **+29% / +29% weighted** (CIs span zero), strongest at **10–25c** (+28% to +38% weighted; 2–5c −8% weighted) | 14 accounts ($0.80M profit), A2 Z 4.1–7.7, maker 0%–92%. **Fragility:** `0xab51c5` earned 93% of PnL in `2026Q3`, **98.6% in 3 consecutive weeks** (ex-top-3-weeks ROI +3.0%), and 105% at `≤ 5c` (mismatched with trade sample's 10–25c edge); cohort −15.3% | **Plausible but fragile / regime-dependent** |
| P-new | **Capitulation selling near deadlines** | Consistent with 6–24h bucket and maker advantage; pre-decision post-`end_date` fills noisy (−8%/−9% unw.) | **5-wallet single-operator cluster:** 4 parallel wallets (`2024-12-29/31 -> 2025-12-10`, ROI 50–100%) rotated to `0xfd4263` (`2025-12-11 -> 2026-04-07`, ROI 34%), then stopped. Pre-`end_date` entries earned **64–98% of PnL (+48% to +123% ROI)** vs weaker grace-window ROI (+3% to +93%) | **Pre-end effect real, but 1 operator, decaying, inactive since Apr 2026** |

## 3. Where literature and data disagree, and why it matters

1. **Category sign versus who actually profits (and stratum weighting).** Unweighted trade tables
   and working papers show positive returns in weather and crypto. Stratum-weighting collapses
   weather to near zero (+7%/−6%) and flips `crypto_updown` strongly negative (−31%), and heavy
   long-shot buyers lost money in *every* category—including after uncensoring 69 high-activity
   accounts.
2. **Exits and the martingale bound.** Clean pre-decision, non-dust SELL-side MFE never exceeds
   50% for a 2× target in any band (31–49%), fully reconciling trade data with the martingale
   literature. Profitable flippers do not beat a 2× barrier; they buy passively at the bottom tick
   and sell 1–2 ticks higher (1.1–1.5×), capturing bid-ask spread.
3. **Specialisation.** Forecasting literature emphasises domain experts; here, specialists are the
   smaller high-ROI minority (21 holders), while 42 of 71 robust accounts are generalist passive
   flippers with zero or negative resolution-picking skill.
4. **Thin markets.** Executed trades in the smallest markets (< 100k volume) had the worst returns.
5. **YES versus NO.** Unweighted trades favour NO, while stratum-weighted trades, paths, and the
   wallet cohort contradict it. Treat as open.

## 4. Gaps and unexploited intersections

- **Fair-value-gated passive tail bidding.** Flippers quote passively without a view (and lose on
  everything left held); holders have a view but some cross the spread (`0x530e6c` is 100% taker)
  or exit winners early (`0xab51c5`). Combining external fair value with passive-only entry and
  fair-value-gated exits remains largely unobserved.
- **Structure + correlation discipline.** Binary over NegRisk, 6h–30d before scheduled end, and
  **week/asset-factor correlation caps** (because same-week crypto strikes act as one bet, not 48
  independent events).
- **Daily-repetition laboratories.** Weather ladders offer daily feedback to validate sizing and
  execution infrastructure quickly—with clear recognition that live capital capacity caps out in
  the low thousands before ROI compresses (`0x6a8d17`).

## 5. Methodological lessons carried forward

1. Never measure horizons from the realised close (spurious cheap-YES leakage).
2. Always match volume filters to the venue's native unit (Gamma share volume, not USDC).
3. Cluster trade bootstraps by `event_id` (and stress-test macro-correlated domains by week), and
   report both unweighted and stratum-weighted pooled results.
4. Restrict MFE/excursion tests strictly to pre-decision (`ttd_h > 0`), non-dust (`usd >= 10`),
   executable SELL-side prints.
5. Deduplicate cross-status `(CLOSED, OPEN)` position records before computing two-sided exposure,
   PnL, or ROI; paginate structural activity counts completely; and verify maker/taker joins with
   fee-tolerant size matching.
6. Uncensor truncated high-activity wallets before asserting capacity ceilings—and check wallet
   start/stop timestamps for operator clustering before counting independent confirmations.

## 6. Confidence

| Claim | Confidence | Why |
|---|---|---|
| Generic long-shot buying loses; worse for takers, NegRisk, long-dated, < 10c | **High** | Three views agree; unweighted & stratum-weighted CIs exclude zero in core cells; matches literature |
| Robust directional accounts are rare (8.7% sample), mostly passive, small-stake, diversified, exit-driven | **High** | 71 accounts post-structural & post-uncensoring; strong contrasts vs 764 others |
| Capacity is small (tens of thousands concurrent; no institutional directional sports/long-shot operators hidden by truncation) | **High** | Confirmed empirically after uncensoring 69/71 truncated non-MM accounts; exit-adjusted peak concurrent $0.6k–$64.8k |
| Weather buckets are underpriced at tiny scale | **Moderate (tiny scale) / Low (at scale)** | Unweighted trades & S-tier wallets strong, but stratum-weighted trades near zero (+7%/−6%) and `0x6a8d17` compresses to 5.5% at $188k |
| Crypto barrier tails are systematically underpriced | **Low–Moderate** | Positive weighted & unweighted in trades (wide CIs spanning zero), but flagship account `0xab51c5` got 93% of PnL in `2026Q3`, 98.6% in 3 weeks, and at ≤5c where trade sample is weak |
| Deadline capitulation bids remain profitable today | **Low–Moderate** | Strictly pre-`end_date` edge was real (64–98% of PnL), but all 5 accounts are one operator cluster whose ROI decayed (100%->34%) and stopped in April 2026 |
| Sports moneyline reverse bias | **Low** | Wide CI (−56% to +99%), weighted +1.9%, zero directional sports holders after uncensoring |
| Cheap NO beats cheap YES | **Low** | Unweighted vs weighted trades, paths, and cohort conflict |

Limits of this run: one 2,808-market trade sample (2,804 post-volume filter); wallet pool of 2,251
(2 non-MM accounts > 400k positions still truncated); no order-book snapshots; maker/taker inferred
from feed membership; 9 high-frequency dossier activity feeds capped at 120k rows; no direct
Polygon chain-log verification of the indexed activity.
