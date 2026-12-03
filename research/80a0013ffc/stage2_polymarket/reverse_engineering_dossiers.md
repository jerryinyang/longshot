# Stage 2: Reverse-Engineering Dossiers & Strategy Archetype Catalog

> **Source Data:** Full population audits, direct `/v2/trades?taker_only=true` maker/taker attribution, entry-span decompositions, and CLV/MFE coverage diagnostics in [reverse_engineering_dossiers.json](file://research/80a0013ffc/data/reverse_engineering_dossiers.json) (`33` dossiers: `17` multi-event positive-EV, `8` selective low-breadth, `8` `Tier D` negative-EV controls).

---

## 1. Population-Level Behavioral Audits (Testing Naive Winner-vs-Loser Myths)

Before examining individual archetypes, full-population audits across all non-MM accounts (`N = 63` multi-event accounts; `N = 92` with `>= 5` positions) **refute three simplistic behavioral claims** and isolate what *actually* differs:

### 1.1 Sizing Elasticity (`sizing_beta` of `log(stake_usd)` on `log(entry_vwap)`, strictly `n >= 5`)
| Population Group | Accounts ($N$) | `beta > 0` (%) | `beta > +0.35` (%) | Median `beta` | Mean `beta` | Range (`min, max`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Multi-Event Positive-EV (`Tier A/B/C`)** | **17** | **100.0%** (`17/17`) | 76.5% (`13/17`) | **+0.744** | **+0.765** | `[+0.146, +1.914]` |
| **Multi-Event Negative-EV (`Tier D`, All)** | **46** | **78.3%** (`36/46`) | 52.2% (`24/46`) | **+0.396** | **+0.359** | `[-0.739, +1.655]` |
| — *`Tier D` Leaderboard* | 24 | 66.7% (`16/24`) | 41.7% (`10/24`) | +0.247 | +0.256 | `[-0.739, +1.339]` |
| — *`Tier D` Organic Flow* | 22 | **90.9%** (`20/22`) | 63.6% (`14/22`) | +0.427 | +0.472 | `[-0.632, +1.655]` |
| **All Non-MM (`n >= 5`)** | 92 | 82.6% (`76/92`) | 56.5% (`52/92`) | +0.434 | +0.426 | `[-6.932, +2.032]` |

*Unvarnished Verdict:* Having `sizing_beta > 0` does **NOT** separate winners from losers (`78.3%` of all `Tier D` losers and `90.9%` of organic losers also have `beta > 0` — e.g., `trader-9c0f57` had `beta = +1.339` and lost `-$327k`, `trader-bf9ca2` had `beta = +1.655` and lost `-$67k`). Most Polymarket traders naturally stake less USD on 2¢ tickets than 20¢ tickets (share-count or liquidity constraints). Positive-EV accounts do exhibit a steeper median slope (`+0.744` vs `+0.396`), making positive probability-scaled sizing a **necessary hygiene floor, never a standalone edge signal**.

### 1.2 Direct Maker/Taker Attribution & Entry-Span Decomposition
Distinguishing **instantaneous `<3 min` multi-fill sweeps** from **genuine `>= 1h` laddering** and measuring exact maker/taker role via `/v2/trades?user=...&taker_only=true` exposes a sharp reality check:

| Population / Dossier Group | Accounts ($N$) | Median of Median Entry Span | Mean `% Laddered (>=1h)` | Mean `% Instant Sweep (<3m)` | Mean `% Single-Fill` | Dossier Median **Maker $ Share** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Multi-Event Positive-EV** | 17 | `0.003h` | **26.7%** | 16.8% | 41.6% | **36.0%** (`64.0%` Taker) |
| **Multi-Event Negative-EV (`Tier D`)** | 46 (8 dossiers) | `0.045h` | **26.3%** | 13.8% | 36.6% | **23.6%** (`76.4%` Taker) |
| **Selective Low-Breadth (`ev < 6`)** | 8 dossiers | — | — | — | — | **36.9%** (`63.1%` Taker) |

*Unvarnished Verdict:*
- **Raw fill count / entry span does NOT distinguish winners from losers** (`26.7%` vs `26.3%` multi-hour laddering). Many large winners execute instantaneously via aggressive taker sweeps (`trader-1820c5`: `0.7%` maker, `67%` instant sweeps; `trader-9af893`: `0.0%` maker, `43%` instant sweeps; `0x7795..9a17`: `0.0%` maker; `trader-42b0a2`: `0.0%` maker), while large losers ladder patiently as passive makers (`trader-9c0f57`: **`79.0%` maker**, `76%` laddered, lost `-$327k`; `trader-bf647f`: **`77.4%` maker**, 75 events, lost `-22.3%`).
- **Modest Maker Tilt:** Across dossiers, positive-EV operators do show a moderately higher median USDC maker share (`36.0%` vs `23.6%`), and passive execution clearly saves spread cost *conditional on possessing valid fair-value edge*, but passivity alone cannot overcome negative selection EV.

### 1.3 CLV / MFE Coverage Audit (Why H6 Is Currently Inconclusive)
| Dossier Group | Total LS Positions | MFE Tracked (`n`) | MFE Coverage | 24h CLV Tracked (`n`) | 24h CLV Coverage |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Multi-Event Positive-EV (`17`)** | 426 | 51 | **12.0%** | 27 | **6.3%** |
| **Selective Low-Breadth (`8`)** | 38 | 9 | **23.7%** | 3 | **7.9%** |
| **Tier D Negative Controls (`8`)** | 298 | 12 | **4.0%** | 3 | **1.0%** |

*Unvarnished Verdict:* Polymarket's CLOB `prices-history` endpoint drops or truncates historical price trajectories for **`88%–96%`** of settled long-shot tokens (including `0/88` for `trader-08c288`, `0/48` for `trader-f2109c`, `0/18` for `trader-306526`, `0/111` for `trader-bf647f`). Consequently, **H6 (intermediate CLV/MFE skill separation) CANNOT be validated from archived CLOB `prices-history`** and must be evaluated prospectively via live orderbook/midpoint logging in Phase 5.

---

## 2. Verified Strategy Archetype Catalog

### Archetype 1: Quantitative Weather Ensemble Specialist *(Strongest Multi-Event + Organic Replication)*
- **Exemplars:**
  - `trader-08c288` (`Tier B`, `LEADERBOARD`, `Trunc=Y` — **48 canonical events**, 88 positions, `$5,916` staked, `+$5,551` PnL, **`+93.8%` ROI**, 90% CI **`[+18.4%, +158.1%]`**, **`L1O = +66.1%`**, `96%` Weather).
  - **`trader-f2109c`** (`Tier B`, **`ORGANIC_FLOW` — independent non-leaderboard replication**, `Trunc=Y` — **44 canonical events**, 48 positions, `$1,129` staked, `+$317` PnL, **`+28.1%` ROI**, 90% CI `[-23.3%, +96.7%]`, **`L1O = +12.0%`**, `83%` Weather, **`+39.1%` ROI on 45 Weather positions**).
- **Corrected Exit-Mode Mechanism (After Separating `SETTLEMENT_CASHOUT`):**
  - `trader-08c288`'s biggest wins (*London max temp 25°C*: `Yes @ 0.147` → sold at `exit_vwap = 0.996` for `+$2,068`, `+576%`; *Milan >=30°C*: `Yes @ 0.190` → sold at `0.998` for `+$1,505`, `+426%`) were **`SETTLEMENT_CASHOUT`** (`5` positions, `$1,051` staked, `+$5,729` PnL — cashing out already-won tickets at `99.5¢+` for fast capital recycling, NOT intermediate swings!).
  - Crucially, `trader-08c288` was **profitable on BOTH Hold-Equivalent selection (`$4,237` staked → `+$4,518`, `+106.6%` ROI) AND genuine pre-certainty `CONVEXITY_SWING` (`5` pos, `$600` staked → `+$798`, `+133.0%` ROI) + `PARTIAL_FREE_ROLL` (`10` pos, `$1,079` → `+$235`, `+21.8%` ROI)**.
  - Independently in `ORGANIC_FLOW`, `trader-f2109c` made **`+$298` on `$259` (`+115.2%` ROI)** across `11` genuine `CONVEXITY_SWING` trades and `+$85` on hold-equivalent weather bets (`1.09` legs/event, `36.0%` maker USDC share, `35%` laddered `>=1h`).
  - *Execution Reality:* `trader-08c288` achieves `78.8%` maker by fill count (`736/934`), but only **`18.6%` maker by USDC volume** (crossing the spread when taking larger high-conviction clips, laddering `54.5%` of positions over `median 1.40h`).
- **Capacity & Replicability:** **Low-Medium Capacity (`$5k–$30k` bankroll)** due to thin daily temperature books; **Very High Systematic Replicability** (public ECMWF/GFS/HRRR ensembles + METAR intraday updates vs. slow retail NegRisk temperature bins).

---

### Archetype 2: Niche Cultural / Broadcast Specialist *(Strict CI > 0, Complete Non-Truncated History)*
- **Exemplar:** `trader-42b0a2` (`Tier B`, `LEADERBOARD`, **`Trunc=N`**, 7 canonical events, 10 positions, `$6,129` staked, `+$30,762` PnL, **`+501.9%` ROI**, 90% CI **`[+212.5%, +840.1%]`**, **`L1O = +341.5%`**, `zHE = +3.93`, `86%` Culture/Tech).
- **Reverse-Engineered Mechanism:**
  - Exploits **low-attention / specialized niche markets** (`Culture/Tech` is the sole `LEADERBOARD` category with 90% CI > 0: `+97.5%`, CI `[+5.4%, +221.1%]`, `L1O = +56.5%`, `L2O = +34.9%`, and the least negative `ORGANIC_FLOW` category at `-3.7%`).
  - Concentrated on Eurovision 2026 sub-markets (*Bulgaria televote winner* `Yes @ 0.104` → `0.999` cashout, `+$16,326`; *Bulgaria Top 3* `Yes @ 0.245` → `0.982` cashout, `+$8,589`), executing **`100%` as an aggressive taker (`0.0%` maker)** when specialized odds/voting-model information arrived.
- **Capacity & Replicability:** **Low-Medium Capacity (`$5k–$50k`)**; **Moderate Semi-Systematic Replicability** (domain-specific cultural/awards/voting data vs. generalist retail pools; small event sample $N=7$ still warrants caution).

---

### Archetype 3: High-Variance Sports & Esports Underdog Operator *(High Capacity, High Concentration Variance)*
- **Exemplars:**
  - `trader-9af893` (`Tier A`, `LB`, `Trunc=N` — 7 events, `$169,206` staked, `+$354,467`, `+209.5%`, **`L1O = -55.7%`**, `0%` maker, `100%` `NEAR` band; single `$121k` CS2 upset *Lynn Vision vs Heroic @ 0.242* → `+$381k`).
  - `trader-e4cf6d` (`Tier A`, `LB`, `Trunc=Y` — 27 events, `$34,365` staked, `+$38,815`, `+112.9%`, `L1O = -16.3%`, **`78.4%` maker**; MMA/UFC underdogs, e.g., *Trent Miller @ 0.239* across 97 fills / `65.5h` → `+$42.3k`).
  - `trader-4eeb9f` (`Tier B`, `ORGANIC_FLOW`, `Trunc=Y` — **43 events**, `$2,200` staked, `+$389`, `+17.7%`, `L1O = -10.9%`, `41.1%` maker, `100%` Sports `NEAR` soccer spreads/moneylines; `CLV 24h` tracked on 3/43 = `+8.9%`).
  - `0xc172..47cb` (`Tier B`, `ORGANIC_FLOW`, `Trunc=N` — 17 events, `$1,053` staked, `+$1,597`, `+151.7%`, `L1O = -20.2%`, `58%` true `CONVEXITY_SWING`, e.g., *Women's Cricket India @ 0.180 → 0.790* = `+$1,707`).
  - *Selective (`ev < 6`, high luck caveat):* `trader-1820c5` (`3` events, `$239k` staked → `+$442k`, `0.7%` maker), `0xE16D..5e30` (`5` events, `$59.7k` → `+$55.6k`, `L1O = -8.2%`), `trader-5030e5` (`4` events, `$12.6k` → `+$34.0k`).
- **Direct Negative-EV Controls in Sports:** `trader-bf9ca2` (`ORG`, `$172k` staked, `-39.0%`), `0x2c33..0563` (`LB`, `$78k` staked, `-100.0%`), `trader-b0b484` (`ORG`, 65 events, `-38.1%`, `0%` maker), `trader-bf647f` (`ORG`, 75 events, `-22.3%` despite `77.4%` maker!).
- **Unvarnished Takeaway:** Unlike the prior distorted run, **unselected Sports long-shot buying in `ORGANIC_FLOW` loses `-37.5%`** (and multi-event `LEADERBOARD` Sports drops to `-21.7%` on `L1O`). Profitable Sports operators concentrate heavily in **`NEAR` (`15¢–25¢`)** single-match formats (CS2, UFC, Tennis, Cricket, Soccer spreads) where external sharp-book pricing (Pinnacle/Betfair) exists, but **no Sports account in our sample had a 90% CI strictly above zero** due to high variance and single-bet skew.

---

### Archetype 4: Concentrated Political / Corporate Catalyst Sniper *(Whale Scale, Extreme Single-Event Risk)*
- **Exemplars:**
  - `trader-306526` (`Tier A`, `LB`, `Trunc=Y` — 12 events, `$241,054` staked, `+$1,171,308`, `+485.9%`, **`L1O = -20.4%`**, `65.1%` maker, `89%` `SETTLEMENT_CASHOUT` — almost entirely driven by *$\ge 2\%$ 3rd-party vote* `Yes @ 0.141 → 0.913`, `$215.5k` across 311 fills / `364.5h` → `+$1.18M`).
  - `0x7795..9a17` (`Tier A`, `LB`, `Trunc=N` — 13 events, `$77,436` staked, `+$279,456`, `+360.9%`, **`L1O = +8.0%`**, `0.0%` maker — captured nested corporate deadline rungs *Jensen Huang rejoins NVIDIA by Nov 30* `@ 0.055 → 0.969` `+$158k` and *by Dec 31* `@ 0.134 → 0.975` `+$118k`, properly clustered as **1 canonical event** under our remediated pipeline!).
  - `trader-95c872` (`Tier B`, `LB`, `Trunc=N` — 6 events, `$16,521` staked, `+$74,637`, `+451.8%`, `L1O = +3.4%`, `zHE = +4.18` — hit *US strike Iran Feb 28 @ 0.046* for `+$75.8k`, while losing `-94%` on an adjacent Iran partial exit).
- **Direct Negative-EV Controls in Politics/Macro:** `trader-9c0f57` (`LB`, `$344k` staked, **`-95.0%`**, despite `79.0%` maker & `76%` laddering — lost `-$141.8k` on *Trump Bitcoin reserve* across 492 fills!), `trader-614e61` (`LB`, 30 events, `$135k` staked, **`-58.7%`**, despite `86%` swing exits!), `trader-3010c1` (`LB`, `$100k` staked, `-78.8%`).
- **Capacity & Replicability:** **High Capacity (`$50k–$250k+`)**, **Low Systematic Replicability** (discretionary event judgment; extreme binary concentration risk where 1 event accounts for `80%–100%+` of total PnL).

---

### Archetype 5: Passive Multi-Week Catalyst Convexity Swing Trader *(Selective / Low-Breadth Signal Only)*
- **Exemplars:**
  - `trader-105b74` (`Selective`, `LB`, `ev = 5`, 11 pos, `$17,746` staked, `+$1,727`, `+9.7%`, 90% CI `[+2.5%, +22.0%]`, `L1O = +3.3%`, **`100%` true `CONVEXITY_SWING`**, **`72.0%` maker**, `100%` laddered `>=1h` over median `160.6h` — e.g., *Trump wins every swing state* `@ 0.123 → 0.160`, `+30%`).
  - `trader-5281eb` (`Selective`, `LB`, `ev = 2`, `$10,115` staked, `+$19,270`, `+190.5%`, **`97.9%` maker**, `Fed rate hike in 2026 @ 0.180 → 0.533` over `427h` = `+$19.4k`).
  - `trader-33f716` (`Tier C`, `LB`, `ev = 34`, `$20,031` staked, `+$1,395`, `+7.0%`, `L1O = -28.3%`, `73%` true `CONVEXITY_SWING`, `1.5%` maker).
- **Critical Counter-Evidence:** `trader-614e61` (`86%` swing, `-58.7%`), `trader-3010c1` (`75%` swing, `-78.8%`), `trader-1461d4` (`ORG`, `59%` swing, `-39.5%`), and the aggregate `-8.9%` (organic) / `-14.6%` (LB) ROI of true `CONVEXITY_SWING` prove that **swinging without a genuine catalyst or fair-value signal loses money systematically**.

---

## 3. Summary Comparison of Verified Archetypes

| Archetype | Strongest Evidence / Replication | Robustness (`CI > 0` / `L1O > 0`) | Target Band | Primary Exit | Capacity | Systematic Replicability |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **1. Weather Ensemble Specialist** | `trader-08c288` (LB, 48 ev) + `trader-f2109c` (ORG, 44 ev) | **Strongest** (`trader-08c288` CI `[+18%, +158%]`, both `L1O > 0`) | `CORE` / `NEAR` (`7¢–22¢`) | Hold/Cashout + Swing | Low-Med (`$5k–$30k`) | **Very High** |
| **2. Niche Culture / Broadcast Specialist** | `trader-42b0a2` (LB, 7 ev) + `Culture/Tech` LB CI > 0 | **Moderate** (CI `[+213%, +840%]`, `L1O = +342%`, small $N$) | `CORE` / `NEAR` (`10¢–25¢`) | Hold / Cashout | Low-Med (`$5k–$50k`) | **Medium** |
| **3. Sports / Esports Underdog (`NEAR`)** | `trader-9af893`, `trader-e4cf6d`, `trader-4eeb9f` (ORG, 43 ev), `0xc172` (ORG) | **Noisy** (`ORG` Sports `-37.5%`; `LB` Sports `L2O = -18.5%`) | `NEAR` (`15¢–25¢`) | Hold / Live Swing | **High (`$50k–$500k+`)** | **High** (needs sharp-book feed) |
| **4. Political / Corporate Catalyst Sniper** | `trader-306526`, `0x7795..9a17`, `trader-95c872` | **Fragile** (`trader-306526` `L1O = -20.4%`; `LB` Politics `L1O = -0.9%`) | `CORE` / `NEAR` | Hold / Cashout | High (`$50k–$250k`) | Low (Discretionary) |
| **5. Passive Catalyst Convexity Swing** | `trader-105b74` (`ev=5`), `trader-5281eb` (`ev=2`), `trader-33f716` (`ev=34`) | **Unproven in Aggregate** (True `CONVEXITY_SWING` = `-8.9%` ORG / `-14.6%` LB) | `CORE` / `NEAR` | True `CONVEXITY_SWING` (`<0.85`) | Med-High (`$25k–$200k`) | Medium (needs catalyst signal) |
