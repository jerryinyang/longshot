# Stage 2: Long-Shot Classification Rubric & Empirical Cross-Cuts

> **Purpose:** Formalize the remediated Tier 1 (Position) and Tier 2 (Account) classification pipeline and report strictly separated empirical cross-cuts for the **outcome-agnostic `ORGANIC_FLOW` baseline** (`N = 1,120` positions, `875` canonical events, `$303,030` staked) versus the **PNL-seeded `LEADERBOARD` cohort** (`N = 882` positions, `589` canonical events, `$2,734,962` staked). Every slice reports event-clustered 90% bootstrap CIs (`n_boot = 2,000`) plus Leave-Top-1-Out (`L1O`), Leave-Top-2-Out (`L2O`), and Drop-Worst-1 (`DW1`) sensitivity.

---

## 1. Cohort Survivorship Separation: `ORGANIC_FLOW` vs. `LEADERBOARD`

Separating outcome-agnostic trade flow from PNL-seeded leaderboard wallets exposes a **+100 percentage-point survivorship spread** that invalidates pooling both cohorts as a "market baseline":

| Cohort & Breadth Filter | Wallets | Positions ($N$) | Canonical Events | Staked ($) | Realized PnL ($) | ROI | Win Rate | Boot 90% CI (`n=2000`) | L1O ROI | L2O ROI | DW1 ROI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`ORGANIC_FLOW` (All Clean)** | 63 | 1,120 | 875 | $303,030 | -$112,046 | **-37.0%** | 15.7% | `[-70.3%, +13.5%]` | -54.9% | -67.8% | -27.9% |
| **`ORGANIC_FLOW` (Multi-Event `ev>=6`)** | 27 | 927 | 743 | $289,241 | -$110,797 | **-38.3%** | 15.8% | `[-72.5%, +14.8%]` | -57.2% | -70.8% | -29.0% |
| **`LEADERBOARD` (All Clean)** | 86 | 882 | 589 | $2,734,962 | +$1,723,578 | **+63.0%** | 17.3% | `[-12.4%, +145.9%]` | +21.7% | +1.5% | +75.3% |
| **`LEADERBOARD` (Multi-Event `ev>=6`)** | 36 | 712 | 486 | $1,909,998 | +$1,244,252 | **+65.1%** | 15.4% | `[-33.8%, +159.5%]` | +4.0% | -19.9% | +78.4% |
| *Combined Pool (Diagnostic Only)* | *149* | *2,002* | *1,413* | *$3,037,991* | *+$1,611,532* | *+53.0%* | *16.4%* | *`[-16.2%, +123.5%]`* | *+15.4%* | *-2.9%* | *+63.6%* |

*Key Statistical Takeaway:* Even inside the PNL-seeded `LEADERBOARD` cohort, extreme right-tail concentration causes the 90% bootstrap CI to cross zero (`[-12.4%, +145.9%]` all-clean; `[-33.8%, +159.5%]` multi-event), and dropping just the top 2 canonical events flips multi-event leaderboard ROI from `+65.1%` to **`-19.9%`**. Unselected `ORGANIC_FLOW` confirms a harsh baseline FLB of **`-37.0%` to `-38.3%`** (`L1O = -54.9%` to `-57.2%`).

---

## 2. Tier 1: Position-Level Characterization & Exclusion Audit

### 2.1 Entry Price Bands (Symmetric Across `YES`, `NO`, and Named Outcomes)

| Cohort | Band | Entry Range | $N$ Pos | Events | Staked ($) | PnL ($) | ROI | Win Rate | Boot 90% CI | L1O ROI | DW1 ROI |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`ORGANIC_FLOW`** | **ULTRA** | `0.005–0.05` | 145 | 123 | $12,855 | -$1,670 | **-13.0%** | 8.3% | `[-58.0%, +78.6%]` | -42.4% | +7.4% |
| **`ORGANIC_FLOW`** | **CORE** | `0.05–0.15` | 457 | 390 | $72,833 | -$42,005 | **-57.7%** | 13.4% | `[-74.5%, -35.4%]` | -63.7% | -49.9% |
| **`ORGANIC_FLOW`** | **NEAR** | `0.15–0.25` | 518 | 464 | $217,342 | -$68,372 | **-31.5%** | 19.9% | `[-77.8%, +44.9%]` | -56.6% | -16.9% |
| **`LEADERBOARD`** | **ULTRA** | `0.005–0.05` | 203 | 141 | $139,717 | -$4,622 | **-3.3%** | 7.4% | `[-76.2%, +130.8%]` | -59.1% | +17.4% |
| **`LEADERBOARD`** | **CORE** | `0.05–0.15` | 371 | 285 | $1,237,909 | +$899,936 | **+72.7%** | 15.1% | `[-61.5%, +217.6%]` | -27.1% | +95.0% |
| **`LEADERBOARD`** | **NEAR** | `0.15–0.25` | 308 | 274 | $1,357,336 | +$828,264 | **+61.0%** | 26.6% | `[-18.2%, +127.0%]` | +26.7% | +68.5% |

*Calibration Takeaway:* In `ORGANIC_FLOW`, every price band has negative expected return (`-13.0%` to `-57.7%`; `L1O = -42.4%` to `-63.7%`). In `LEADERBOARD`, `CORE` (`+72.7%`) flips to `-27.1%` on `L1O` (driven by a single `$1.18M` political hit), while `NEAR` (`+61.0%`) survives `L1O` (`+26.7%`) before turning slightly negative on `L2O` (`-6.0%`).

### 2.2 Four-Way Exit Mode Classification (Ex-Post Endogeneity Removed)

Positions on **resolved markets only** (`settled_price is not None`) are classified into four mutually exclusive exit modes, strictly separating pre-settlement cash-outs of already-won bets (`SETTLEMENT_CASHOUT`) from genuine intermediate probability-expansion swings (`CONVEXITY_SWING`):

| Cohort | Exit Mode | Operational Rule | $N$ Pos | Events | Staked ($) | PnL ($) | ROI | Win Rate | Boot 90% CI | L1O ROI | DW1 ROI |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`ORGANIC_FLOW`** | `HOLD_TO_RESOLUTION` | `sell_ratio < 0.15` | 897 | 733 | $252,966 | -$180,634 | **-71.4%** | 6.3% | `[-90.4%, -36.3%]` | -86.8% | -66.3% |
| **`ORGANIC_FLOW`** | `SETTLEMENT_CASHOUT` | `sell_ratio >= 0.80` & `exit >= 0.85` | 35 | 32 | $4,782 | +$24,796 | **+518.5%** | 100.0% | `[+425.9%, +681.6%]` | +531.1% | +518.5% |
| **`ORGANIC_FLOW`** | *`HOLD_EQUIVALENT`* | *`HOLD + CASHOUT` combined* | *932* | *755* | *$257,748* | *-$155,839* | ***-60.5%*** | *9.9%* | *`[-81.8%, -19.6%]`* | *-75.2%* | *-53.6%* |
| **`ORGANIC_FLOW`** | **`CONVEXITY_SWING`** | `sell_ratio >= 0.80` & `exit < 0.85` | **152** | **130** | **$29,228** | **-$2,594** | **-8.9%** | **46.1%** | **`[-29.2%, +36.2%]`** | **-15.0%** | **+9.8%** |
| **`ORGANIC_FLOW`** | `PARTIAL_FREE_ROLL` | `0.15 <= sell_ratio < 0.80` | 36 | 36 | $16,053 | +$46,386 | +289.0% | 38.9% | `[-44.0%, +340.1%]` | **-28.5%** | +304.4% |
| **`LEADERBOARD`** | `HOLD_TO_RESOLUTION` | `sell_ratio < 0.15` | 620 | 449 | $1,969,414 | +$279,021 | +14.2% | 8.6% | `[-45.5%, +76.3%]` | -12.9% | +24.3% |
| **`LEADERBOARD`** | `SETTLEMENT_CASHOUT` | `sell_ratio >= 0.80` & `exit >= 0.85` | 24 | 21 | $264,814 | +$1,551,648 | **+585.9%** | 100.0% | `[+456.0%, +865.4%]` | +760.8% | +585.9% |
| **`LEADERBOARD`** | *`HOLD_EQUIVALENT`* | *`HOLD + CASHOUT` combined* | *644* | *463* | *$2,234,228* | *+$1,830,669* | ***+81.9%*** | *12.0%* | *`[-11.7%, +174.8%]`* | *+32.4%* | *+96.3%* |
| **`LEADERBOARD`** | **`CONVEXITY_SWING`** | `sell_ratio >= 0.80` & `exit < 0.85` | **169** | **131** | **$341,781** | **-$50,016** | **-14.6%** | **37.3%** | **`[-36.7%, +10.4%]`** | **-20.9%** | **-1.2%** |
| **`LEADERBOARD`** | `PARTIAL_FREE_ROLL` | `0.15 <= sell_ratio < 0.80` | 69 | 62 | $158,953 | -$57,076 | -35.9% | 18.8% | `[-52.1%, -8.5%]` | -44.5% | -26.2% |

*Critical Finding (Reversing Prior Naive Swing Conclusion):* Once `SETTLEMENT_CASHOUT` (`+$1.58M` combined across 59 positions, 100% win rate) and unresolved open swings (`218` positions) are cleanly removed from `CONVEXITY_SWING`, **unselected pre-certainty `CONVEXITY_SWING` is NEGATIVE EV in BOTH cohorts** (`-8.9%` in `ORGANIC_FLOW`, `-14.6%` in `LEADERBOARD`, `-26.5%` in multi-event `LEADERBOARD`). In `ORGANIC_FLOW`, genuine convexity swinging *dramatically reduces drag* relative to holding to resolution (`-8.9%` vs `-60.5%` hold-equivalent, with `46.1%` hit rate), and `PARTIAL_FREE_ROLL`'s `+289.0%` organic headline collapses to `-28.5%` after dropping a single outlier (`trader-bf9ca2`'s `+$47k` CS2 partial exit). Active exit management is a **variance-reduction and drag-mitigation tool, NOT a standalone positive-EV generator without selection edge**.

### 2.3 Tier 1 False-Positive Exclusion Audit (Strictly Symmetric)

| Filter | Operational Rule | Excluded ($N$) | Symmetry / Audit Detail |
| :--- | :--- | :---: | :--- |
| **Dust / Zero-Intent** | `buy_usdc < $10.00` | 5,703 | Price- and outcome-blind |
| **Symmetric Late / Post-End** | Exact `endDate` `< 1.0h` before/after scheduled end (or `date_only < -24h`) | 2,893 | **Zero outcome conditioning:** `317` winners (`settled=1`), `2,387` losers (`settled=0`), `189` unresolved (`2,889` exact `<1h`, `4` past-day date-only) |
| **Two-Sided / Partial Hedge** | Opposing side on same `condition_id` `>= 15%` of leg (`>= $10`) OR `>= $5,000` | 1,968 | `1,966` via `>=15%` ratio + `2` large partial hedges caught by `>= $5,000` absolute rule |
| **NegRisk / SMC Arb** | `SPLIT`/`MERGE`/`CONVERSION` on market/event OR `>=4` sibling legs summing `>=0.75` (`>=8` legs) | 1,424 | Removes full-set mint/merge/conversion arbitrage |
| **Truncated History** | `sell_shares > 1.10 * buy_shares` | 138 | Entry predated the 2,500-record activity window |
| **Unresolved Markets (Tracked Separately)** | `settled_price is None` (applied identically to holds, swings, partials, cash-outs) | 1,704 | `$324,363` staked (`1,226` organic, `478` LB; `1,416` open holds, `218` open swings, `30` open partials, `40` open cash-outs) |

---

## 3. Empirical Cross-Cuts by Category, Ex-Ante Horizon, and Outcome Side

### 3.1 By Market Category (Authoritative CLOB Tag Taxonomy)

| Category | Cohort | $N$ Pos | Events | Staked ($) | PnL ($) | ROI | Boot 90% CI | L1O ROI | L2O ROI | DW1 ROI |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Crypto** | `ORGANIC_FLOW` | 46 | 40 | $4,929 | -$3,318 | **-67.3%** | `[-93.1%, -1.1%]` | -87.3% | -89.6% | -40.4% |
| **Crypto** | `LEADERBOARD` | 77 | 40 | $220,262 | -$214,022 | **-97.2%** | `[-99.0%, -79.1%]` | -97.8% | -98.2% | -92.0% |
| **Culture/Tech** | `ORGANIC_FLOW` | 59 | 29 | $6,161 | -$226 | **-3.7%** | `[-43.7%, +46.7%]` | -17.3% | -26.9% | +14.6% |
| **Culture/Tech** | `LEADERBOARD` | 66 | 55 | $37,140 | +$36,219 | **+97.5%** | **`[+5.4%, +221.1%]`** | **+56.5%** | **+34.9%** | +146.6% |
| **Economics/Finance** | `ORGANIC_FLOW` | 35 | 20 | $21,922 | -$5,737 | **-26.2%** | `[-77.8%, +79.8%]` | -61.0% | -62.7% | -6.5% |
| **Economics/Finance** | `LEADERBOARD` | 179 | 106 | $541,020 | -$57,980 | **-10.7%** | `[-72.6%, +120.6%]` | -64.1% | -68.7% | +34.6% |
| **Politics/Geopolitics** | `ORGANIC_FLOW` | 20 | 18 | $10,084 | -$5,714 | **-56.7%** | `[-89.1%, -42.8%]` | -58.4% | -60.2% | -79.3% |
| **Politics/Geopolitics** | `LEADERBOARD` | 244 | 157 | $1,009,992 | +$1,169,158 | **+115.8%** | `[-38.7%, +255.7%]` | **-0.9%** | -21.9% | +140.7% |
| **Sports** | `ORGANIC_FLOW` | 825 | 661 | $253,883 | -$95,067 | **-37.5%** | `[-77.0%, +21.9%]` | -59.1% | -74.9% | -26.4% |
| **Sports** | `LEADERBOARD` | 161 | 125 | $909,120 | +$777,782 | **+85.5%** | `[-30.8%, +163.5%]` | +36.1% | **-18.5%** | +98.7% |
| **Weather** | `ORGANIC_FLOW` | 135 | 108 | $6,051 | -$1,984 | **-32.8%** | `[-57.9%, -0.2%]` | -40.8% | -48.5% | -27.4% |
| **Weather** | `LEADERBOARD` | 153 | 104 | $16,204 | +$13,627 | **+84.1%** | `[-40.6%, +282.0%]` | -14.6% | -28.4% | +108.8% |

*Empirical Finding:*
- **Crypto is a catastrophic trap in BOTH cohorts** (`-67.3%` organic, `-97.2%` leaderboard, 90% CI strictly negative in both!).
- **No category is positive EV unconditionally in `ORGANIC_FLOW`:** Even Sports loses `-37.5%` (`L1O = -59.1%`) among unselected organic long-shot buyers, proving that **selection skill / cross-book edge is required** rather than blind Sports buying.
- **Concentration warning in `LEADERBOARD`:** Politics (`+115.8%`) collapses to `-0.9%` on `L1O`; Sports (`+85.5%`) holds `+36.1%` on `L1O` before dropping to `-18.5%` on `L2O` (multi-event LB Sports is `-21.7%` on `L1O`); **Culture/Tech (`+97.5%`, 90% CI `[+5.4%, +221.1%]`, `L1O = +56.5%`, `L2O = +34.9%`)** is the single leaderboard category whose 90% CI excludes zero and survives `L2O` (and is also the least negative organic category at `-3.7%`), though sample scale is modest (`$37.1k` LB / `$6.2k` organic).

### 3.2 By Ex-Ante Scheduled Horizon (`endDate - first_buy_ts`, Never `closedTime`)

| Ex-Ante Horizon | Cohort | $N$ Pos | Events | Staked ($) | PnL ($) | ROI | Boot 90% CI | L1O ROI | L2O ROI | DW1 ROI |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`1h – 24h`** | `ORGANIC_FLOW` | 475 | 393 | $138,602 | -$47,381 | **-34.2%** | `[-83.8%, +58.3%]` | -75.3% | -79.8% | -9.3% |
| **`1h – 24h`** | `LEADERBOARD` | 330 | 231 | $549,680 | +$398,694 | **+72.5%** | `[-40.8%, +170.5%]` | +4.1% | -20.5% | +93.7% |
| **`1 – 7 days`** | `ORGANIC_FLOW` | 291 | 250 | $70,670 | -$49,645 | **-70.2%** | `[-82.2%, -10.5%]` | -73.2% | -75.1% | -46.4% |
| **`1 – 7 days`** | `LEADERBOARD` | 171 | 142 | $567,410 | +$340,546 | **+60.0%** | `[-66.2%, +157.2%]` | -42.9% | -56.9% | +73.4% |
| **`7 – 30 days`** | `ORGANIC_FLOW` | 56 | 43 | $20,387 | -$6,698 | **-32.9%** | `[-51.3%, +2.4%]` | -37.7% | -42.4% | -29.0% |
| **`7 – 30 days`** | `LEADERBOARD` | 122 | 88 | $619,279 | +$1,058,600 | **+170.9%** | `[-70.3%, +377.9%]` | **-29.2%** | -68.2% | +226.0% |
| **`> 30 days`** | `ORGANIC_FLOW` | 33 | 26 | $10,087 | +$892 | **+8.8%** | `[-75.2%, +163.2%]` | -68.1% | -72.2% | +60.0% |
| **`> 30 days`** | `LEADERBOARD` | 129 | 81 | $581,017 | -$277,835 | **-47.8%** | `[-79.1%, +14.0%]` | -70.9% | -74.9% | -31.0% |
| *`date_only_midnight_utc`* | `ORGANIC_FLOW` | 264 | 183 | $63,142 | -$9,258 | -14.7% | `[-87.3%, +108.1%]` | -74.9% | -83.3% | +45.9% |
| *`date_only_midnight_utc`* | `LEADERBOARD` | 129 | 90 | $417,556 | +$203,592 | +48.8% | `[-40.6%, +155.4%]` | +12.0% | -27.9% | +72.2% |

*Empirical Correction (Dismantling the Old Inverted-U Artifact):* Once the asymmetric `<1h` winner-only snipe filter is replaced with a **symmetric** ex-ante `endDate` cutoff, the prior "`<24h = -94.4%` vs `7–30d = +250.6%` inverted-U" **disappears completely**:
- `1h–24h` is `+72.5%` in `LEADERBOARD` (`L1O = +4.1%`) and `-34.2%` in `ORGANIC_FLOW` — NOT a `-94%` trap.
- `7–30d` in `LEADERBOARD` (`+170.9%`) is driven by a **single event** (`trader-306526`'s `+$1.18M` 3rd-party vote cash-out) and crashes to **`-29.2%` on `L1O`** (`-68.2%` on `L2O`), while `ORGANIC_FLOW` loses `-32.9%`.
- The only robust horizon penalty confirmed across `LEADERBOARD` (`-47.8%`, `L1O = -70.9%`) and `ORGANIC_FLOW` `L1O` (`-68.1%`) is **`> 30 days` capital-lockup drag** (consistent with Page & Clemen 2013).

### 3.3 By Outcome Framing (`YES` vs `NO` vs `NAMED_OUTCOME`)

| Outcome Side | Cohort | $N$ Pos | Events | Staked ($) | PnL ($) | ROI | Win Rate | Boot 90% CI | L1O ROI | DW1 ROI |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`YES`** | `ORGANIC_FLOW` | 402 | 293 | $44,205 | -$9,497 | **-21.5%** | 18.7% | `[-46.6%, +14.8%]` | -37.9% | -13.4% |
| **`YES`** | `LEADERBOARD` | 605 | 378 | $1,661,237 | +$1,019,602 | **+61.4%** | 17.5% | `[-39.2%, +181.5%]` | -10.8% | +79.2% |
| **`NO`** | `ORGANIC_FLOW` | 57 | 49 | $15,921 | -$10,082 | **-63.3%** | 14.0% | **`[-75.9%, -57.5%]`** | -64.5% | -69.6% |
| **`NO`** | `LEADERBOARD` | 150 | 129 | $240,675 | -$107,612 | **-44.7%** | 14.7% | `[-72.7%, +2.6%]` | -58.9% | -31.6% |
| **`NAMED_OUTCOME`** | `ORGANIC_FLOW` | 661 | 544 | $242,904 | -$92,467 | **-38.1%** | 14.1% | `[-78.7%, +23.8%]` | -60.8% | -26.6% |
| **`NAMED_OUTCOME`** | `LEADERBOARD` | 127 | 118 | $833,049 | +$811,588 | **+97.4%** | 19.7% | `[-27.6%, +182.8%]` | +45.3% | +112.8% |

*Empirical Finding (Strong Refutation of Naive H1):* Cheap `NO` (`<= 25¢`) is the **worst-performing framing in BOTH cohorts** (`-63.3%` in `ORGANIC_FLOW`, 90% CI `[-75.9%, -57.5%]`; `-44.7%` in `LEADERBOARD`, `-57.5%` in multi-event `LEADERBOARD`, 90% CI `[-80.7%, -14.3%]`). Even after removing the asymmetric `<1h` snipe filter and large partial hedges, indiscriminate buying of `<25¢` `NO` contracts loses heavily.

---

## 4. Tier 2: Account-Level Qualification & Cohort Breakdown

| Tier | Qualification Criteria | `LEADERBOARD` ($N$) | `ORGANIC_FLOW` ($N$) | Combined ($N$) |
| :--- | :--- | :---: | :---: | :---: |
| **`TIER_A_PRIORITY_SCALE_EXP`** | `ev >= 6`, `staked >= $25k`, `ROI >= +15%`, non-MM | **4** | **0** | **4** |
| **`TIER_B_NIMBLE_SPECIALIST`** | `ev >= 6`, `$1k <= staked < $25k`, `ROI >= +15%`, non-MM | **4** | **5** | **9** |
| **`TIER_C_LARGE_MODERATE`** | `ev >= 6`, `staked >= $25k`, `0% <= ROI < +15%`, non-MM | **3** | **0** | **3** |
| **`TIER_C_MODERATE_POSITIVE`** | `ev >= 6`, `$500 <= staked < $25k`, `0% <= ROI < +15%`, non-MM | **1** | **0** | **1** |
| **`TIER_D_NEGATIVE_CONTROL`** | `ev >= 6`, `staked >= $500`, `ROI < 0%`, non-MM | **24** | **22** | **46** |
| **`EXCLUDED_LOW_BREADTH`** | `ev < 6` OR `staked < $500`, non-MM | 91 | 50 | 141 |
| **`EXCLUDED_MM_ARB`** | `two_sided_ratio > 0.35` OR `smc_ratio > 0.15` | 13 | 10 | 23 |
| **Total Ingested Wallets** | — | **140** | **87** | **227** |
