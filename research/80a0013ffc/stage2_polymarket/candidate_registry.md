# Stage 2: Prioritized Candidate Registry

> **Full Machine-Readable Registry:** See [candidate_registry.csv](file://research/80a0013ffc/data/candidate_registry.csv) (`227` accounts) and [account_summary.json](file://research/80a0013ffc/data/account_summary.json).  
> **Ranking & Hygiene Principle:** Prioritized by **Account Size** (`ls_staked_usd`, `ls_realized_pnl_usd`) $\times$ **Expectancy** (`ls_roi`, `n_boot = 2,000` canonical-event bootstrap 90% CI, `L1O` Leave-Top-1-Out ROI, and conservative clustered Hold-Equivalent Z-score `zHE`). Explicit tags show `Cohort` (`LEADERBOARD` vs `ORGANIC_FLOW`) and `Trunc` (`Y` if activity hit the 2,500-record pagination cap, `N` if full history).

---

## 1. Multi-Event Positive-Expectancy Specialists (Strict `ev >= 6` & `staked >= $500` Gate)

Out of `63` multi-event (`ev >= 6`, `staked >= $500`) non-MM/arb accounts (`36` `LEADERBOARD` + `27` `ORGANIC_FLOW`), **`17` accounts achieved positive realized long-shot ROI** (`12/36` = `33.3%` in PNL-seeded `LEADERBOARD`; **`5/27` = `18.5%` in outcome-agnostic `ORGANIC_FLOW`**). However, **only `5` of these `17` remain positive after dropping their single largest canonical event (`L1O > 0%`)**, and **only `2` (`trader-08c288` and `trader-42b0a2`) have event-clustered 90% bootstrap CIs strictly above zero**:

| Rank | Tier | Handle (`Wallet`) | Cohort | Trunc | Events (`Pos`) | LS Staked ($) | LS PnL ($) | LS ROI | L1O ROI | Event Boot 90% CI | `zHE` | Swing / Cashout % | Top Category |
| :-: | :--- | :--- | :---: | :-: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **1** | **Tier A** | `trader-306526` (`0x2728..a83c`) | `LB` | Y | 12 (18) | $241,054 | +$1,171,308 | +485.9% | **-20.4%** | `[-51.9%, +531.1%]` | +2.20 | 8% / **89%** | Politics/Geo (99%) |
| **2** | **Tier A** | `0x7795..9a17` | `LB` | N | 13 (32) | $77,436 | +$279,456 | +360.9% | **+8.0%** | `[-39.9%, +656.0%]` | +2.65 | 9% / 40% | Sports (58%) / Econ (40%) |
| **3** | **Tier A** | `trader-9af893` (`0x0259..769e`) | `LB` | N | 7 (7) | $169,206 | +$354,467 | +209.5% | **-55.7%** | `[-100.0%, +287.7%]` | +1.60 | 0% / 3% | Sports (100%) |
| **4** | **Tier A** | `trader-e4cf6d` (`0xdd22..9ef1`) | `LB` | Y | 27 (33) | $34,365 | +$38,815 | +112.9% | **-16.3%** | `[-45.7%, +236.0%]` | +1.64 | 45% / 0% | Sports (57%) |
| **5** | **Tier B** | `trader-42b0a2` (`0x6979..c2a3`) | `LB` | N | 7 (10) | $6,129 | +$30,762 | +501.9% | **+341.5%** | **`[+212.5%, +840.1%]`** | **+3.93** | 2% / **86%** | Culture/Tech (86%) |
| **6** | **Tier B** | `trader-95c872` (`0x37d1..4e28`) | `LB` | N | 6 (8) | $16,521 | +$74,637 | +451.8% | **+3.4%** | `[-74.2%, +1084.2%]` | **+4.18** | 42% / 0% | Politics/Geo (73%) |
| **7** | **Tier B** | `trader-08c288` (`0x15ce..d5fa`) | `LB` | Y | **48 (88)** | $5,916 | +$5,551 | **+93.8%** | **+66.1%** | **`[+18.4%, +158.1%]`** | +1.37 | 28% / 18% | **Weather (96%)** |
| **8** | **Tier B** | `0xc172..47cb` | **`ORG`** | N | 17 (17) | $1,053 | +$1,597 | +151.7% | -20.2% | `[-60.2%, +259.7%]` | -0.37 | **58%** / 6% | Sports (100%) |
| **9** | **Tier B** | `trader-0f2f23` (`0x05e7..9641`) | `LB` | N | 6 (6) | $6,546 | +$9,954 | +152.1% | -100.0% | `[-100.0%, +883.6%]` | +0.97 | 0% / 0% | Weather (60%) |
| **10** | **Tier B** | `trader-0a6f42` (`0x191b..5b67`) | **`ORG`** | Y | 16 (16) | $3,040 | +$2,037 | +67.0% | -57.7% | `[-91.9%, +404.6%]` | +0.75 | 21% / 0% | Sports (100%) |
| **11** | **Tier B** | `trader-f2109c` (`0x4e5c..d892`) | **`ORG`** | Y | **44 (48)** | $1,129 | +$317 | **+28.1%** | **+12.0%** | `[-23.3%, +96.7%]` | +0.17 | **37%** / 1% | **Weather (83%)** |
| **12** | **Tier B** | `trader-d46092` (`0x1d1d..f2df`) | **`ORG`** | Y | 13 (13) | $1,009 | +$370 | +36.7% | -100.0% | `[-100.0%, +592.5%]` | +0.26 | 0% / 0% | Sports (100%) |
| **13** | **Tier B** | `trader-4eeb9f` (`0xdc9f..905b`) | **`ORG`** | Y | **43 (43)** | $2,200 | +$389 | +17.7% | -10.9% | `[-43.9%, +85.8%]` | +0.58 | 10% / 0% | Sports (100%) |
| **14** | **Tier C** | `trader-a380d5` (`0xe5b7..5ee3`) | `LB` | Y | 6 (6) | $97,690 | +$12,603 | +12.9% | -100.0% | `[-100.0%, +615.4%]` | +0.09 | 0% / 0% | Sports (100%) |
| **15** | **Tier C** | `trader-3f1cf9` (`0xc658..b784`) | `LB` | Y | 11 (15) | $188,886 | +$23,677 | +12.5% | -80.0% | `[-91.3%, +211.6%]` | +0.09 | 8% / 0% | Econ/Fin (63%) |
| **16** | **Tier C** | `trader-33f716` (`0x876b..1703`) | `LB` | Y | 34 (44) | $20,031 | +$1,395 | +7.0% | -28.3% | `[-45.4%, +88.6%]` | +0.49 | **73%** / 5% | Politics/Geo (51%) |
| **17** | **Tier C** | `trader-df5a75` (`0x6575..b198`) | `LB` | Y | 18 (22) | $63,085 | +$55 | +0.1% | -94.0% | `[-98.6%, +278.1%]` | +0.01 | 3% / 0% | Econ/Fin (50%) |

*Critical Robustness Observation:*
- **Highest-Confidence Multi-Event Operators:** `trader-08c288` (`48` canonical weather events, `+93.8%` ROI, 90% CI `[+18.4%, +158.1%]`, `L1O = +66.1%`) and its **independent non-leaderboard organic replication `trader-f2109c`** (`44` canonical weather events, `+28.1%` ROI, `L1O = +12.0%`), alongside `trader-42b0a2` (`7` events, complete non-truncated history, `+501.9%` ROI, 90% CI `[+212.5%, +840.1%]`, `L1O = +341.5%`, `zHE = +3.93`) and `0x7795..9a17` (`13` events, complete history, `+360.9%`, `L1O = +8.0%`, `zHE = +2.65`).
- **Single-Event Concentration Caveat:** Most large-scale `Tier A` / `Tier C` winners (`trader-306526` `L1O = -20.4%`, `trader-9af893` `L1O = -55.7%`, `trader-e4cf6d` `L1O = -16.3%`, `trader-3f1cf9` `L1O = -80.0%`, `trader-a380d5` `L1O = -100.0%`) rely on **1 decisive hit** to cross break-even — a structural property of right-skewed binary payoffs that requires extreme caution when attributing skill from `<30` events.

---

## 2. Selective Low-Breadth Cohort (`2 <= ev < 6`, Explicitly Flagged for Luck / Survivorship Risk)

These `LEADERBOARD` accounts deploy long-shot bets selectively inside the activity window (`2–5` canonical events). Because `ev < 6`, **they are excluded from multi-event rankings and cannot establish statistical repeatability** (note `L1O = -100%` on 5 of 8); they are logged strictly as structural execution case studies:

| Rank | Handle (`Wallet`) | Trunc | Overall LB PnL | Events (`Pos`) | LS Staked ($) | LS PnL ($) | LS ROI | L1O ROI | Maker $ Share | Swing % | Top Category |
| :-: | :--- | :-: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **S1** | `trader-1820c5` (`0xc2e7..be51`) | Y | $5,833,300 | 3 (3) | $239,070 | +$441,583 | +184.7% | -100.0% | **0.7%** | 0% | Sports (100%) |
| **S2** | `trader-b30c39` (`0x94a4..6356`) | Y | $3,640,944 | 2 (4) | $39,792 | +$156,369 | +393.0% | -100.0% | 42.0% | 0% | Politics/Geo (96%) |
| **S3** | `0xE16D..5e30` (`0xe16d..5e30`) | Y | $1,038,884 | 5 (6) | $59,748 | +$55,603 | +93.1% | -8.2% | 12.9% | 0% | Sports (100%) |
| **S4** | `trader-5030e5` (`0xf68a..5b1b`) | Y | $483,526 | 4 (5) | $12,613 | +$33,996 | +269.5% | -100.0% | 50.4% | 0% | Sports (100%) |
| **S5** | `trader-5281eb` (`0xd7f8..89e4`) | Y | $2,320,271 | 2 (2) | $10,115 | +$19,270 | +190.5% | -100.0% | **97.9%** | **98%** | Econ/Fin (100%) |
| **S6** | `trader-b9d1d8` (`0x983e..6748`) | N | $1,322,141 | 2 (2) | $50,427 | +$11,620 | +23.0% | -100.0% | 31.9% | 0% | Sports (100%) |
| **S7** | `trader-95fc1b` (`0x71ed..d338`) | Y | $589,971 | 4 (5) | $4,736 | +$6,468 | +136.5% | +357.6% | 0.0% | **86%** | Econ/Fin (100%) |
| **S8** | `trader-105b74` (`0x6af7..0ff1`) | Y | $118,426 | 5 (11) | $17,746 | +$1,727 | +9.7% | +3.3% | **72.0%** | **100%** | Politics/Geo (100%) |

---

## 3. Contrasting `Tier D` Negative-EV Control Cohort (4 Largest `LEADERBOARD` + 4 Largest `ORGANIC_FLOW`)

Selecting the largest-staked multi-event losers from **both** cohorts provides an honest diagnostic benchmark against naive behavioral hypotheses:

| Control | Handle (`Wallet`) | Cohort | Trunc | Events (`Pos`) | LS Staked ($) | LS PnL ($) | LS ROI | Event Boot 90% CI | `sizing_beta` | Maker $ Share | Swing % | Top Category |
| :-: | :--- | :---: | :-: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **C1** | `trader-9c0f57` (`0x1d04..ed05`) | `LB` | Y | 17 (17) | $344,090 | -$327,034 | **-95.0%** | `[-99.1%, -80.9%]` | **+1.339** | **79.0%** | 6% | Politics/Geo (58%) |
| **C2** | `trader-614e61` (`0xe1e7..5fb6`) | `LB` | Y | 30 (40) | $134,787 | -$79,171 | **-58.7%** | `[-67.7%, -50.9%]` | -0.009 | 14.7% | **86%** | Politics/Geo (68%) |
| **C3** | `trader-3010c1` (`0x7e44..e83f`) | `LB` | N | 13 (16) | $100,133 | -$78,931 | **-78.8%** | `[-93.5%, -37.1%]` | -0.595 | 31.6% | **75%** | Crypto (53%) |
| **C4** | `0x2c33..0563` | `LB` | Y | 11 (11) | $77,978 | -$77,978 | **-100.0%** | `[-100.0%, -100.0%]` | **+0.839** | **49.1%** | 0% | Sports (100%) |
| **C5** | `trader-bf9ca2` (`0x1610..ae49`) | `ORG` | Y | 9 (9) | $171,938 | -$67,074 | **-39.0%** | `[-97.7%, +54.5%]` | **+1.655** | 15.7% | 8% | Sports (100%) |
| **C6** | `trader-1461d4` (`0x5e09..e03a`) | `ORG` | N | 14 (24) | $28,118 | -$11,092 | **-39.5%** | `[-64.8%, +15.0%]` | +0.204 | 5.9% | **59%** | Econ/Fin (67%) |
| **C7** | `trader-bf647f` (`0xf33d..24ca`) | `ORG` | Y | **75 (111)** | $13,359 | -$2,978 | **-22.3%** | `[-50.2%, +8.6%]` | **+0.421** | **77.4%** | **44%** | Sports (44%) |
| **C8** | `trader-b0b484` (`0xf52b..d547`) | `ORG` | Y | **65 (70)** | $10,159 | -$3,871 | **-38.1%** | `[-73.5%, -0.0%]` | **+0.889** | 0.0% | 1% | Sports (100%) |

---

## 4. Excluded Non-Directional / Market-Maker Accounts (Audit Trail)

`23` wallets (`13` `LEADERBOARD` + `10` `ORGANIC_FLOW`) were excluded as `EXCLUDED_MM_ARB` (`two_sided_ratio > 0.35` or `smc_ratio > 0.15`), preventing spread-capture bots, liquidity-reward farmers, and NegRisk split/merge/conversion arbitrageurs from contaminating directional long-shot statistics.
