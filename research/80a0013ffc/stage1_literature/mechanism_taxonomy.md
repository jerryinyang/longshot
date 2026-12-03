# Stage 1: Taxonomy of Long-Shot Edge Mechanisms

> **Purpose:** Explicitly separate **Negative-EV Traps** (where long-shot buying systematically loses money and must be avoided) from **Candidate Positive-EV Regimes** (where theoretical and empirical mechanisms support positive expected value for low-implied-probability contracts).

---

## 1. Negative-EV Traps (What to Avoid)

| Trap ID | Trap Name | Mechanism | Empirical Evidence | Polymarket Signature |
| :--- | :--- | :--- | :--- | :--- |
| **T1** | **Salient Retail Lottery ("YES" Optimism Tax)** | Prospect Theory probability overweighting ($w(p) > p$) + affirmative framing bias causes retail bettors to bid up exciting, narrative-rich low-$p$ `YES` contracts. | Snowberg & Wolfers (2010); Bondarenko (2014); Becker (2025/2026, secondary practitioner); Cardozo & Rivero-Wildemauwe (2026): raw Polymarket purchases $<10¢$ lose **$-19.3¢/\$1$**. | High retail wallet count, aggressive market buys on viral/headline `YES` outcomes at $1¢$–$10¢$ (e.g., extreme crypto price targets, sensational political rumors). |
| **T2** | **Long-Horizon Capital-Lockup Compression** | At distant expiries, rational arbitrageurs refuse to tie up capital in $95¢$ favorites for a $5\%$ return over 6 months; prices compress toward 50¢, leaving distant long-shots overpriced. | Page & Clemen (2013); Qiu & Qiu (2026): distant-horizon long-shots are systematically overpriced. | Long-dated contracts ($>60$–$180$ days to expiry) trading at $3¢$–$12¢$ with stagnant volume and low near-term catalyst probability. |
| **T3** | **Long-Shot Spread & Tick-Floor Tax** | Minimum tick granularity ($0.01$ or $0.001$) and wide relative bid-ask spreads at extreme prices impose a massive effective transaction cost on aggressive takers. | Dubach (2026): documented **long-shot spread premium** across 600 Polymarket markets; Bürgi et al. (2025/2026): taker role underperformance. | Crossing a $2¢$–$4¢$ spread to buy at $5¢$ (an instant $-25\%$ to $-40\%$ drag on entry). |
| **T4** | **Dead-Tail Sub-Market Dilution (Multi-Outcome Noise)** | In categorical / NegRisk markets with 10–50 outcomes, tick floors ($0.1¢$–$1¢$) force dozens of effectively zero-probability outcomes to trade above true value. | Cardozo & Rivero-Wildemauwe (2026): equal-weighted contracts lose $-6.3¢/\$1$ while parent-event grouping flips to $+4.1¢/\$1$. | Spraying blindly across $0.5¢$–$2¢$ "Other" or eliminated-candidate bins in large NegRisk pools. |
| **T5** | **Parameter-Uncertainty Over-Betting (Kelly Ruin)** | At $p = 0.05$, a $1\%$ absolute estimation error ($\hat{p} = 0.06$ vs true $p = 0.04$) flips perceived EV from $+20\%$ to true $-20\%$; plug-in Kelly sizes catastrophically large. | Baker & McHale (2013); MacLean, Thorp & Ziemba (2011); Poluri (2026). | Large concentrated stakes on single uncalibrated point-estimate forecasts without shrinkage or event caps. |
| **T6** | **Execution & Finality Hazards (Ghost Fills / UMA Traps)** | Off-chain match / on-chain settlement gaps allow adversarial order cancellation ("Ghost Fills"); post-outcome UMA disputes look like cheap tails but are governance/oracle games. | Shen et al. (2026) ($103.7M spared via reverts); Nechepurenko (2026). | Chasing stale quotes milliseconds after breaking news, or buying $5¢$–$15¢$ shares during active UMA dispute windows. |

---

## 2. Candidate Positive-EV Regimes (What to Hunt in Stage 2)

Despite the aggregate negative return of raw `<10¢` flow, the literature identifies **six distinct, theoretically grounded regimes** where buying low-implied-probability contracts ($p \le 0.25$) can generate positive expectancy:

### Regime P1: Contrarian Cheap-`NO` Against Overconfident Favorites (Late-Stage & Sentiment Crowding)
- **Mechanism:** Asymmetric framing and favorite crowding invert the FLB when the crowd becomes prematurely certain of a salient `YES` outcome (e.g., $85¢$–$97¢$). Buying `NO` at $3¢$–$15¢$ is mathematically a long-shot contract, yet avoids the affirmative "YES optimism tax" (Becker 2025/2026, secondary practitioner).
- **Empirical Anchor:** Qiu & Qiu (2026) show that in Polymarket weather markets, **favorite overpricing in the final 1–12 hours is nearly an order of magnitude larger** than distant-horizon long-shot overpricing, making late-stage `Buy NO` the dominant positive-EV trade. Gray & Gray (1997) and Forrest & Simmons (2007) document analogous sentiment-driven favorite overpricing in sports.
- **Who Is on the Other Side:** Impatient favorite-grinders chasing "safe" $3\%$–$10\%$ yields near expiry and sentiment-driven `YES` buyers.

### Regime P2: Sports & High-Variance Underdog Reverse-FLB
- **Mechanism:** In low-scoring or high-variance sports (MLB, NHL, MMA, tournament upsets, live in-play swings), recreational capital disproportionately backs marquee favorites and reacts excessively to single in-game events (e.g., early goal/turnover), temporarily depressing underdog prices below fair value.
- **Empirical Anchor:** Cardozo & Rivero-Wildemauwe (2026) find that Polymarket's aggregate FLB is **surprisingly absent in Sports** (unlike Crypto and Politics). Sports finance literature confirms RFLB in MLB/NHL moneylines and late-season NFL spreads.
- **Who Is on the Other Side:** Public sports bettors chasing favorites and panic-selling live positions during in-game momentum swings.

### Regime P3: Passive Liquidity Provision / Panic-Dump Harvesting in Tails
- **Mechanism:** Because Polymarket exhibits a pronounced **long-shot spread premium** (Dubach 2026) and thinner top-of-book depth in stressed regimes, aggressive retail panic-sellers dumping positions into thin bids temporarily push prices well below fundamental value. Resting passive limit bids at deep discounts harvests both the spread and mean-reversion convexity.
- **Empirical Anchor:** Bürgi, Deng & Whelan (2026) and Becker (2025/2026, secondary practitioner) report systematic wealth transfer from impatient takers to patient makers across prediction markets.
- **Who Is on the Other Side:** Margin-stressed, emotionally capitulating, or impatient takers demanding immediate exit liquidity.

### Regime P4: Convexity Harvesting (Probability-Expansion Swings Without Hold-to-Expiry)
- **Mechanism:** A binary contract bought at $p = 0.06$ does not need to resolve `YES` to generate strong positive EV. If a scheduled or unscheduled catalyst (poll release, debate, court ruling, macro print, injury news, geopolitical escalation) causes implied probability to expand to $p = 0.20$–$0.40$, selling or **free-rolling** (selling 25%–50% of shares to recoup 100% of stake) monetizes intermediate volatility/convexity while avoiding binary resolution decay.
- **Empirical Anchor:** Adjacent deep-OTM options literature (Bondarenko 2014; Constantinides, Jackwerth & Savov 2013 on OTM hold-to-expiry negative carry vs. intermediate convexity); Polymarket high-attention swing dynamics (Mancino et al. 2026).
- **Methodological Safeguard:** Empirical tests MUST separate genuine pre-certainty `CONVEXITY_SWING` (`exit_vwap < 0.85`) from `SETTLEMENT_CASHOUT` (`exit_vwap >= 0.85`), since selling an already-won contract at `95¢–99¢` before oracle finalization is economically a winning hold, not an intermediate swing.
- **Who Is on the Other Side:** Late-arriving momentum chasers and news-reactive retail traders buying *after* the narrative becomes consensus.

### Regime P5: Deadline-Ladder & Term-Structure / NegRisk Structural Mispricing
- **Mechanism:**
  1. **Deadline Ladders ("Whether vs. When"):** Fan, Sun & Zhao (2026) show that only ~1/8 of Polymarket price information reflects timing, while a small cohort of large accounts consistently extracts timing profits across multi-deadline ladders.
  2. **NegRisk Asymmetric Conversion Friction:** Gebele, Mutzel & Matthes (2026) prove that Polymarket's NegRisk Adapter only supports pre-settlement `NO -> YES` conversion, leaving the unsupported `YES` side prone to longer-lived structural dislocations.
  3. **Parent-Event Grouping:** Cardozo & Rivero-Wildemauwe (2026) show parent-event-grouped long-shots earn **$+4.1¢/\$1$**, indicating selective multi-outcome mispricings where the sum or distribution across sibling outcomes misprices specific non-favorite contenders.
- **Who Is on the Other Side:** Single-contract retail traders ignoring cross-contract term-structure or sibling-market probability budgets.

### Regime P6: Niche / Neglected Domain Information Edge (Low-Attention Markets)
- **Mechanism:** Under Barberis (2013) ambiguity aversion and Mancino et al. (2026) attention concentration, capital floods headline markets while niche domains (local elections, obscure regulatory rulings, weather models, niche sports/esports, specific economic releases, awards) suffer from under-reaction to specialized public data or quantitative models.
- **Empirical Anchor:** Mancino et al. (2026) show Polymarket's attention mass is concentrated in a tiny fraction of headline contracts; Fan et al. (2026) show 44% of unscheduled geopolitical events were still underpriced 24 hours before first Web report.
- **Who Is on the Other Side:** Uninformed generalist liquidity providers and slow-updating crowd priors.

---

## 3. Summary Decision Matrix for Stage 2 Filtering

```text
RAW LOW-PRICE FILL (p <= 0.25)
 ├── Is it Market-Making / Two-Sided Quoting?           --> EXCLUDE (Non-directional)
 ├── Is it NegRisk Bundle Arb / Split-Merge-Convert?    --> EXCLUDE (Riskless/Hedged Arb)
 ├── Is it a Hedge against a dominant opposing leg?     --> EXCLUDE (Insurance leg)
 ├── Is it Post-Outcome / UMA Dispute Sniping?          --> EXCLUDE (Settlement latency/governance)
 ├── Is it Dust (< $10 notional)?                       --> EXCLUDE (Zero-intent noise)
 └── REMAINING: GENUINE DIRECTIONAL LONG-SHOT
      ├── Trap Check: Salient retail YES lottery?       --> Expect negative EV (Baseline control)
      └── Edge Check: P1 (Cheap NO) / P2 (Sports) / P3 (Passive) /
                      P4 (Convexity Swing) / P5 (Ladder/NegRisk) / P6 (Niche)
                      --> Evaluate Account Size x Expectancy + CLV / Mark-to-Market Edge
```
