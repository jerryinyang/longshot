# Parlay & Synthetic Long-Shot Math (Track A, pillar C)

_Every number in this file is produced by `scripts/parlay_math.py` (pure Python; Monte Carlo seeds fixed). Re-run the script to regenerate this file. Raw values: `raw/parlay_math_results.json`._

Source ids in brackets refer to `literature_matrix.csv`.

## 1. Set-up and notation

* A leg is a binary token bought at price `q` that pays 1 if it wins. True win probability `p`; edge `e = p/q - 1` (so `p = q(1+e)`). Return on a winning leg is `1/q - 1`; Kelly net odds `b = (1-q)/q`.
* Costs are modelled as a proportional surcharge `c` on the entry price (effective price `q(1+c)`). On Polymarket a taker pays `fee = C x feeRate x p x (1-p)` per C shares [polymarket_docs_fees], i.e. `c_fee = feeRate x (1-q)` per $ of notional; a half-spread `h` (in price units) adds `c_spread = h/q`. Makers pay no fee.
* **(a) Fractional Kelly on singles** -- stake `lambda f*` of bankroll on each leg, `f* = (p-q)/(1-q)` (Kelly for a binary contract; equivalently `(p - q)/(1 - q)` as in [beygelzimer_langford_pennock_2012]).
* **(b) Sequential all-in ladder** -- stake S, roll the entire proceeds into the next leg k times ("synthetic parlay", zero combo vig).
* **(c) Simultaneous combo** -- one k-leg conjunction contract bought at a quoted price (Polymarket Combos RFQ [polymarket_docs_combos], Kalshi multivariate events [kalshi_docs_multivariate]) or a set of simultaneous singles.

## 2. Closed forms

**Ladder (b), stake 1, k independent legs:**

```text
payout multiple   M_k   = (1 / (q(1+c)))^k
hit probability   P_k   = p^k = q^k (1+e)^k
expected multiple E     = P_k M_k = ((1+e)/(1+c))^k        -> expectancy ((1+e)/(1+c))^k - 1
variance          Var   = P_k M_k^2 - E^2 = E^2 (1/P_k - 1)
ruin probability        = 1 - p^k   (stake lost with certainty unless every leg wins)
E[log terminal]         = -infinity  (any positive probability of 0)
legs for target M       k_M = ceil( ln M / ln(1/(q(1+c))) )
```

Break-even: the ladder has positive expectancy iff `(1+e) > (1+c)`, i.e. **per-leg cost c must be below per-leg edge e** -- the same condition as for a single leg; chaining neither creates nor destroys edge, it exponentiates it: expectancy ~ k(e-c) for small k(e-c) and ~ exp(k(e-c)) - 1 in general. Because P_k = q^k(1+e)^k, the hit rate collapses geometrically.

**Kelly on one leg (a):** `g(f) = p ln(1 + f b) + (1-p) ln(1-f)`, maximised at `f* = (p-q)/(1-q)`; small-edge approximation `g* ~ (p-q)^2 / (2 q (1-q))` per bet [thorp_2006_kelly; maclean_thorp_ziemba_2010]. Thorp's continuous approximation for fraction `lambda` of Kelly: `P(wealth ever falls to x of start) = x^(2/lambda - 1)` and growth `g(lambda f*) ~ (2 lambda - lambda^2) g*`.

**Simultaneous independent singles (a, simultaneous):** with k identical legs open at once and fraction f on each, `G_k(f) = sum_j C(k,j) p^j (1-p)^(k-j) ln(1 + f(j b - (k-j)))`, optimised numerically (Whitrow-type allocation [whitrow_2007]).

## 3. The standard growth-optimality result (why parlaying is never growth-superior)

Grant, Johnstone & Kwon (2008) [grant_johnstone_kwon_2008] show that with multiplicative parlay payouts a Kelly bettor obtains **the same terminal wealth in every state** by (i) betting the legs sequentially with Kelly fractions or (ii) holding at time 0 the simultaneous portfolio of singles + all parlays implied by expanding the product of the sequential wealth factors. Long (2026) [long_2026_parlay_kelly] proves the general version: the simultaneous log-optimal portfolio over singles, doubles, ... is the outer product of one-event Kelly strategies (wealth factorises across events), and forbidding parlays costs only O(eps^4) growth in a low-edge regime. Consequences:

1. A parlay (combo) at **fair multiplicative pricing** adds nothing to a log-utility (growth) investor beyond sequential Kelly singles.
2. The all-in ladder is the parlay with stake fraction 1 at every step -- the `f = 1` corner, which has `E[log W] = -inf` whenever any leg can lose. It is growth-dominated by any fractional-Kelly policy on the same legs [maclean_ziemba_blazenko_1992; samuelson_1971_fallacy].
3. A ladder is only rational as a **ring-fenced lottery ticket**: bounded loss S, convex upside. Its EV is identical in sign to the single-leg edge net of costs; it does not manufacture EV.

_Numerical check (q=0.95, e=1.0%, f*=0.1900):_ sequential Kelly on two legs equals the time-0 portfolio cash 0.6561, single A 0.1539, single B 0.1539, parlay AB 0.0361 (stakes sum to 1.0000); max |difference| in terminal wealth across the 4 states = 0.00e+00.

| A wins | B wins | W sequential Kelly | W singles+parlay portfolio |
|---|---|---|---|
| 1 | 1 | 1.020100 | 1.020100 |
| 1 | 0 | 0.818100 | 0.818100 |
| 0 | 1 | 0.818100 | 0.818100 |
| 0 | 0 | 0.656100 | 0.656100 |

## 4. Worked grid: ladder vs Kelly for q in {0.90, 0.95, 0.98}, e in {0.5%, 1%, 2%}, k in {5, 10, 25, 45}

Zero cost (c = 0). `M` = payout multiple, `P_hit` = p^k, `EV` = expectancy of the ladder stake. `g*` = full-Kelly expected log growth per leg; `k*g*` = Kelly log-growth over the same k legs (sequential); `G_k` = simultaneous-Kelly log growth if all k legs are open at once (optimal common fraction f_sim on each leg, subject to the no-leverage budget k*f_sim < 1; where f_sim = 0.999/k the budget binds, which is why G_k < k*g* for large k or large edges). Rows with q=0.98, e=2% imply p=0.9996 and are shown only for completeness.

| q | e | p | f* (Kelly) | g* per leg | k | M=(1/q)^k | P_hit=p^k | ladder EV | ladder ruin | k*g* (seq Kelly) | f_sim | G_k (simul Kelly) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.90 | 0.5% | 0.9045 | 0.0450 | 0.000114 | 5 | 1.69x | 60.5% | 2.5% | 39.5% | 0.0006 | 0.0450 | 0.0006 |
| 0.90 | 0.5% | 0.9045 | 0.0450 | 0.000114 | 10 | 2.87x | 36.7% | 5.1% | 63.3% | 0.0011 | 0.0449 | 0.0011 |
| 0.90 | 0.5% | 0.9045 | 0.0450 | 0.000114 | 25 | 13.93x | 8.1% | 13.3% | 91.9% | 0.0029 | 0.0400 | 0.0028 |
| 0.90 | 0.5% | 0.9045 | 0.0450 | 0.000114 | 45 | 114.57x | 1.1% | 25.2% | 98.9% | 0.0051 | 0.0222 | 0.0038 |
| 0.90 | 1.0% | 0.9090 | 0.0900 | 0.000463 | 5 | 1.69x | 62.1% | 5.1% | 37.9% | 0.0023 | 0.0896 | 0.0023 |
| 0.90 | 1.0% | 0.9090 | 0.0900 | 0.000463 | 10 | 2.87x | 38.5% | 10.5% | 61.5% | 0.0046 | 0.0891 | 0.0046 |
| 0.90 | 1.0% | 0.9090 | 0.0900 | 0.000463 | 25 | 13.93x | 9.2% | 28.2% | 90.8% | 0.0116 | 0.0400 | 0.0079 |
| 0.90 | 1.0% | 0.9090 | 0.0900 | 0.000463 | 45 | 114.57x | 1.4% | 56.5% | 98.6% | 0.0208 | 0.0222 | 0.0088 |
| 0.90 | 2.0% | 0.9180 | 0.1800 | 0.001906 | 5 | 1.69x | 65.2% | 10.4% | 34.8% | 0.0095 | 0.1760 | 0.0094 |
| 0.90 | 2.0% | 0.9180 | 0.1800 | 0.001906 | 10 | 2.87x | 42.5% | 21.9% | 57.5% | 0.0191 | 0.0999 | 0.0150 |
| 0.90 | 2.0% | 0.9180 | 0.1800 | 0.001906 | 25 | 13.93x | 11.8% | 64.1% | 88.2% | 0.0476 | 0.0400 | 0.0179 |
| 0.90 | 2.0% | 0.9180 | 0.1800 | 0.001906 | 45 | 114.57x | 2.1% | 143.8% | 97.9% | 0.0858 | 0.0222 | 0.0188 |
| 0.95 | 0.5% | 0.9547 | 0.0950 | 0.000245 | 5 | 1.29x | 79.3% | 2.5% | 20.7% | 0.0012 | 0.0948 | 0.0012 |
| 0.95 | 0.5% | 0.9547 | 0.0950 | 0.000245 | 10 | 1.67x | 62.9% | 5.1% | 37.1% | 0.0024 | 0.0945 | 0.0024 |
| 0.95 | 0.5% | 0.9547 | 0.0950 | 0.000245 | 25 | 3.61x | 31.4% | 13.3% | 68.6% | 0.0061 | 0.0400 | 0.0040 |
| 0.95 | 0.5% | 0.9547 | 0.0950 | 0.000245 | 45 | 10.06x | 12.4% | 25.2% | 87.6% | 0.0110 | 0.0222 | 0.0044 |
| 0.95 | 1.0% | 0.9595 | 0.1900 | 0.001013 | 5 | 1.29x | 81.3% | 5.1% | 18.7% | 0.0051 | 0.1877 | 0.0050 |
| 0.95 | 1.0% | 0.9595 | 0.1900 | 0.001013 | 10 | 1.67x | 66.1% | 10.5% | 33.9% | 0.0101 | 0.0999 | 0.0077 |
| 0.95 | 1.0% | 0.9595 | 0.1900 | 0.001013 | 25 | 3.61x | 35.6% | 28.2% | 64.4% | 0.0253 | 0.0400 | 0.0091 |
| 0.95 | 1.0% | 0.9595 | 0.1900 | 0.001013 | 45 | 10.06x | 15.6% | 56.5% | 84.4% | 0.0456 | 0.0222 | 0.0095 |
| 0.95 | 2.0% | 0.9690 | 0.3800 | 0.004370 | 5 | 1.29x | 85.4% | 10.4% | 14.6% | 0.0218 | 0.1998 | 0.0161 |
| 0.95 | 2.0% | 0.9690 | 0.3800 | 0.004370 | 10 | 1.67x | 73.0% | 21.9% | 27.0% | 0.0437 | 0.0999 | 0.0181 |
| 0.95 | 2.0% | 0.9690 | 0.3800 | 0.004370 | 25 | 3.61x | 45.5% | 64.1% | 54.5% | 0.1092 | 0.0400 | 0.0191 |
| 0.95 | 2.0% | 0.9690 | 0.3800 | 0.004370 | 45 | 10.06x | 24.2% | 143.8% | 75.8% | 0.1966 | 0.0222 | 0.0194 |
| 0.98 | 0.5% | 0.9849 | 0.2450 | 0.000669 | 5 | 1.11x | 92.7% | 2.5% | 7.3% | 0.0033 | 0.1998 | 0.0032 |
| 0.98 | 0.5% | 0.9849 | 0.2450 | 0.000669 | 10 | 1.22x | 85.9% | 5.1% | 14.1% | 0.0067 | 0.0999 | 0.0042 |
| 0.98 | 0.5% | 0.9849 | 0.2450 | 0.000669 | 25 | 1.66x | 68.4% | 13.3% | 31.6% | 0.0167 | 0.0400 | 0.0047 |
| 0.98 | 0.5% | 0.9849 | 0.2450 | 0.000669 | 45 | 2.48x | 50.4% | 25.2% | 49.6% | 0.0301 | 0.0222 | 0.0048 |
| 0.98 | 1.0% | 0.9898 | 0.4900 | 0.002981 | 5 | 1.11x | 95.0% | 5.1% | 5.0% | 0.0149 | 0.1998 | 0.0087 |
| 0.98 | 1.0% | 0.9898 | 0.4900 | 0.002981 | 10 | 1.22x | 90.3% | 10.5% | 9.7% | 0.0298 | 0.0999 | 0.0094 |
| 0.98 | 1.0% | 0.9898 | 0.4900 | 0.002981 | 25 | 1.66x | 77.4% | 28.2% | 22.6% | 0.0745 | 0.0400 | 0.0097 |
| 0.98 | 1.0% | 0.9898 | 0.4900 | 0.002981 | 45 | 2.48x | 63.0% | 56.5% | 37.0% | 0.1341 | 0.0222 | 0.0098 |
| 0.98 | 2.0% | 0.9996 | 0.9800 | 0.018230 | 5 | 1.11x | 99.8% | 10.4% | 0.2% | 0.0911 | 0.1998 | 0.0197 |
| 0.98 | 2.0% | 0.9996 | 0.9800 | 0.018230 | 10 | 1.22x | 99.6% | 21.9% | 0.4% | 0.1823 | 0.0999 | 0.0198 |
| 0.98 | 2.0% | 0.9996 | 0.9800 | 0.018230 | 25 | 1.66x | 99.0% | 64.1% | 1.0% | 0.4557 | 0.0400 | 0.0198 |
| 0.98 | 2.0% | 0.9996 | 0.9800 | 0.018230 | 45 | 2.48x | 98.2% | 143.8% | 1.8% | 0.8203 | 0.0222 | 0.0198 |

Reading (q=0.95, e=1%, k=10): the ladder pays 1.67x with probability 66.1%; its expectancy is 10.5% (= 1.01^10 - 1) but it loses the whole stake 33.9% of the time. Full Kelly bets f* = 0.1900 of bankroll per leg and compounds log-wealth by 0.0101 over the same 10 legs (x1.0102 median-type growth), never risking ruin. Note f* is large (Kelly is aggressive on favorites because b is small) -- in practice fractional Kelly with per-event caps is used.

## 5. Ladder length needed for target payouts 3x-20x and the probability of getting there

`k_M` = legs needed (zero cost). `P_hit` and `EV` at that k. `legs_Kelly_med` = number of legs a full-Kelly (and half-Kelly) bettor needs for the *median-path* bankroll to reach the same multiple, `ln M / g(lambda f*)` (Ethier: Kelly maximises the median fortune and minimises expected time to a goal [ethier_2004_median; breiman_1961]).

| q | e | target M | k_M | actual (1/q)^k_M | P_hit | ladder EV | legs to M, full Kelly median | legs to M, half Kelly median |
|---|---|---|---|---|---|---|---|---|
| 0.90 | 0.5% | 3x | 11 | 3.19x | 33.15% | 5.6% | 9634 | 12904 |
| 0.90 | 0.5% | 5x | 16 | 5.40x | 20.07% | 8.3% | 14114 | 18904 |
| 0.90 | 0.5% | 10x | 22 | 10.15x | 10.99% | 11.6% | 20192 | 27046 |
| 0.90 | 0.5% | 20x | 29 | 21.23x | 5.44% | 15.6% | 26270 | 35188 |
| 0.90 | 1.0% | 3x | 11 | 3.19x | 35.01% | 11.6% | 2375 | 3197 |
| 0.90 | 1.0% | 5x | 16 | 5.40x | 21.73% | 17.3% | 3479 | 4683 |
| 0.90 | 1.0% | 10x | 22 | 10.15x | 12.26% | 24.5% | 4978 | 6700 |
| 0.90 | 1.0% | 20x | 29 | 21.23x | 6.29% | 33.5% | 6476 | 8717 |
| 0.90 | 2.0% | 3x | 11 | 3.19x | 39.02% | 24.3% | 576 | 784 |
| 0.90 | 2.0% | 5x | 16 | 5.40x | 25.44% | 37.3% | 844 | 1149 |
| 0.90 | 2.0% | 10x | 22 | 10.15x | 15.22% | 54.6% | 1208 | 1644 |
| 0.90 | 2.0% | 20x | 29 | 21.23x | 8.36% | 77.6% | 1572 | 2138 |
| 0.95 | 0.5% | 3x | 22 | 3.09x | 36.11% | 11.6% | 4484 | 6043 |
| 0.95 | 0.5% | 5x | 32 | 5.16x | 22.72% | 17.3% | 6570 | 8853 |
| 0.95 | 0.5% | 10x | 45 | 10.06x | 12.45% | 25.2% | 9399 | 12666 |
| 0.95 | 0.5% | 20x | 59 | 20.62x | 6.51% | 34.2% | 12228 | 16478 |
| 0.95 | 1.0% | 3x | 22 | 3.09x | 40.27% | 24.5% | 1084 | 1479 |
| 0.95 | 1.0% | 5x | 32 | 5.16x | 26.63% | 37.5% | 1589 | 2167 |
| 0.95 | 1.0% | 10x | 45 | 10.06x | 15.56% | 56.5% | 2273 | 3100 |
| 0.95 | 1.0% | 20x | 59 | 20.62x | 8.72% | 79.9% | 2957 | 4033 |
| 0.95 | 2.0% | 3x | 22 | 3.09x | 50.02% | 54.6% | 251 | 353 |
| 0.95 | 2.0% | 5x | 32 | 5.16x | 36.51% | 88.5% | 368 | 518 |
| 0.95 | 2.0% | 10x | 45 | 10.06x | 24.24% | 143.8% | 527 | 740 |
| 0.95 | 2.0% | 20x | 59 | 20.62x | 15.60% | 221.7% | 686 | 963 |
| 0.98 | 0.5% | 3x | 55 | 3.04x | 43.31% | 31.6% | 1643 | 2261 |
| 0.98 | 0.5% | 5x | 80 | 5.03x | 29.61% | 49.0% | 2407 | 3312 |
| 0.98 | 0.5% | 10x | 114 | 10.01x | 17.65% | 76.6% | 3444 | 4738 |
| 0.98 | 0.5% | 20x | 149 | 20.29x | 10.36% | 110.3% | 4481 | 6165 |
| 0.98 | 1.0% | 3x | 55 | 3.04x | 56.90% | 72.9% | 369 | 531 |
| 0.98 | 1.0% | 5x | 80 | 5.03x | 44.03% | 121.7% | 540 | 777 |
| 0.98 | 1.0% | 10x | 114 | 10.01x | 31.07% | 210.9% | 772 | 1112 |
| 0.98 | 1.0% | 20x | 149 | 20.29x | 21.71% | 340.4% | 1005 | 1447 |
| 0.98 | 2.0% | 3x | 55 | 3.04x | 97.82% | 197.2% | 60 | 114 |
| 0.98 | 2.0% | 5x | 80 | 5.03x | 96.85% | 387.5% | 88 | 166 |
| 0.98 | 2.0% | 10x | 114 | 10.01x | 95.54% | 855.9% | 126 | 238 |
| 0.98 | 2.0% | 20x | 149 | 20.29x | 94.21% | 1811.7% | 164 | 310 |

Reading: at q=0.95 a 10x synthetic long shot needs 45 legs and hits 15.56% of the time even with a genuine 1% edge per leg (a market-implied 10x ticket would hit ~10%); expectancy 56.5%. The same edge compounded by full Kelly reaches 10x on the median path in ~2273 legs with no ruin. **Long ladders on high-q legs (q=0.98) cannot reach 3x within 45 legs** (needs 55 legs).

## 6. Break-even under per-leg cost c

Polymarket taker fee per $ notional at price q: `c_fee = feeRate x (1-q)` [polymarket_docs_fees]. Examples computed below; spread cost of crossing a one-tick half-spread h: `c = h/q`.

| q | c_fee @ feeRate 0.05 | c_fee @ 0.01 | c for h = 0.005 (half of 1c tick) | c for h = 0.0005 (half of 0.1c tick) |
|---|---|---|---|---|
| 0.8 | 1.000% | 0.200% | 0.625% | 0.062% |
| 0.85 | 0.750% | 0.150% | 0.588% | 0.059% |
| 0.9 | 0.500% | 0.100% | 0.556% | 0.056% |
| 0.95 | 0.250% | 0.050% | 0.526% | 0.053% |
| 0.98 | 0.100% | 0.020% | 0.510% | 0.051% |
| 0.99 | 0.050% | 0.010% | 0.505% | 0.051% |
| 0.995 | 0.025% | 0.005% | 0.503% | 0.050% |

Ladder expectancy `((1+e)/(1+c))^k - 1` for q-independent proportional cost c (rows) and edge e (columns), k = 10 and k = 25:

**k = 10**

| c per leg | e=0.5% | e=1.0% | e=2.0% |
|---|---|---|---|
| 0.00% | 5.1% | 10.5% | 21.9% |
| 0.25% | 2.5% | 7.7% | 18.9% |
| 0.50% | 0.0% | 5.1% | 16.0% |
| 1.00% | -4.8% | 0.0% | 10.4% |
| 2.00% | -13.8% | -9.4% | 0.0% |

**k = 25**

| c per leg | e=0.5% | e=1.0% | e=2.0% |
|---|---|---|---|
| 0.00% | 13.3% | 28.2% | 64.1% |
| 0.25% | 6.4% | 20.5% | 54.1% |
| 0.50% | 0.0% | 13.2% | 44.8% |
| 1.00% | -11.7% | 0.0% | 27.9% |
| 2.00% | -31.0% | -21.8% | 0.0% |

Rule: **the ladder is +EV iff every leg is +EV after its own cost** (c < e). A taker ladder at q=0.90 in a 0.05-fee category pays 0.50% per leg in fees alone, which wipes out a 0.5% edge; maker entry (zero fee) or 0.01-fee categories are needed.

### 6.1 Native combo fee vs synthetic ladder fee (Polymarket)

Combos are charged the Combos taker rate 0.05 on the combo price regardless of leg categories [polymarket_docs_fees]. A k-leg combo priced at `Q = q^k` pays fee/notional `0.05 (1-Q)`; a synthetic taker ladder pays `0.05(1-q)` (or `0.01(1-q)`) on each of k legs, compounding. This ignores the RFQ quoter's spread (unknown; it must be measured in Stage 2).

| q | k | combo price q^k | combo taker fee / notional | ladder fees compounded (0.05 legs) | ladder fees compounded (0.01 legs) |
|---|---|---|---|---|---|
| 0.9 | 2 | 0.8100 | 0.95% | 1.00% | 0.20% |
| 0.9 | 3 | 0.7290 | 1.35% | 1.51% | 0.30% |
| 0.9 | 5 | 0.5905 | 2.05% | 2.53% | 0.50% |
| 0.9 | 10 | 0.3487 | 3.26% | 5.11% | 1.00% |
| 0.95 | 2 | 0.9025 | 0.49% | 0.50% | 0.10% |
| 0.95 | 3 | 0.8574 | 0.71% | 0.75% | 0.15% |
| 0.95 | 5 | 0.7738 | 1.13% | 1.26% | 0.25% |
| 0.95 | 10 | 0.5987 | 2.01% | 2.53% | 0.50% |

The fee on a combo is levied once on a lower price (larger 1-Q), so for k>=2 it is comparable to or larger than the compounded per-leg fees; the combo's real cost driver will be the RFQ quote's margin over the product of leg mids (bookmaker parlay margins compound per leg [cortis_2015_accumulators; newall_2015_bookies]).

## 7. Capital-time: per-leg edge vs annualised yield (A1 hurdle 10%/yr)

A favorite held d days from entry to redemption (including UMA settlement lag) with net edge e_net yields `(1+e_net)^(365/d) - 1` if capital is redeployed continuously. Compare with ~3.7-4.0% USDC/T-bill benchmarks [ust_fiscaldata_bill_rates; defillama_usdc_lending] and Polymarket's 3.25% holding reward on a few long-dated events [polymarket_holding_rewards].

| net edge per trade | d = 1 day | d = 3 | d = 7 | d = 30 | d = 90 | d = 365 |
|---|---|---|---|---|---|---|
| 0.10% | 44.0% | 12.9% | 5.3% | 1.2% | 0.4% | 0.1% |
| 0.25% | 148.8% | 35.5% | 13.9% | 3.1% | 1.0% | 0.2% |
| 0.50% | 517.5% | 83.5% | 29.7% | 6.3% | 2.0% | 0.5% |
| 1.00% | 3,678% | 235.6% | 68.0% | 12.9% | 4.1% | 1.0% |
| 2.00% | 137,641% | 1,013% | 180.8% | 27.2% | 8.4% | 2.0% |

Net edge per trade required to clear a 10% annualised hurdle with continuous redeployment: 1d: 0.026%, 3d: 0.078%, 7d: 0.183%, 30d: 0.786%, 90d: 2.378%, 365d: 10.000%. Long-dated 95c contracts (Gebele & Matthes' 'settlement wedge' [gebele_matthes_2026_lockup]) can show large raw 'edges' that are mostly time value, while sub-week favorites need only small net edges -- if capacity and utilisation allow continuous redeployment.

## 8. Correlation: fair combo price vs product-of-marginals

For two legs with marginals pA, pB and indicator (Pearson) correlation rho: `P(A and B) = pA pB + rho sqrt(pA(1-pA) pB(1-pB))`, feasible only within the Frechet bounds `max(0, pA+pB-1) <= P(A and B) <= min(pA, pB)`. If a combo (or a pair of synthetic legs) is priced at the product of leg prices `qA qB`, the correlation edge for the combo buyer is `P(A and B)/(qA qB) - 1`. Max rho for equal marginals p is 1 (P = p); for p=0.9 the independent product is 0.81, the comonotone bound 0.90.

| pA = pB | rho | P(A and B) | product pA pB | combo edge if priced at product | Frechet bounds [lo, hi] |
|---|---|---|---|---|---|
| 0.8 | -0.1 | 0.6240 | 0.6400 | -2.50% | [0.60, 0.8] |
| 0.8 | 0.0 | 0.6400 | 0.6400 | 0.00% | [0.60, 0.8] |
| 0.8 | 0.1 | 0.6560 | 0.6400 | 2.50% | [0.60, 0.8] |
| 0.8 | 0.2 | 0.6720 | 0.6400 | 5.00% | [0.60, 0.8] |
| 0.8 | 0.3 | 0.6880 | 0.6400 | 7.50% | [0.60, 0.8] |
| 0.8 | 0.5 | 0.7200 | 0.6400 | 12.50% | [0.60, 0.8] |
| 0.9 | -0.1 | 0.8010 | 0.8100 | -1.11% | [0.80, 0.9] |
| 0.9 | 0.0 | 0.8100 | 0.8100 | 0.00% | [0.80, 0.9] |
| 0.9 | 0.1 | 0.8190 | 0.8100 | 1.11% | [0.80, 0.9] |
| 0.9 | 0.2 | 0.8280 | 0.8100 | 2.22% | [0.80, 0.9] |
| 0.9 | 0.3 | 0.8370 | 0.8100 | 3.33% | [0.80, 0.9] |
| 0.9 | 0.5 | 0.8550 | 0.8100 | 5.56% | [0.80, 0.9] |
| 0.95 | -0.1 | 0.8977 (infeasible) | 0.9025 | -0.53% | [0.90, 0.95] |
| 0.95 | 0.0 | 0.9025 | 0.9025 | 0.00% | [0.90, 0.95] |
| 0.95 | 0.1 | 0.9073 | 0.9025 | 0.53% | [0.90, 0.95] |
| 0.95 | 0.2 | 0.9120 | 0.9025 | 1.05% | [0.90, 0.95] |
| 0.95 | 0.3 | 0.9167 | 0.9025 | 1.58% | [0.90, 0.95] |
| 0.95 | 0.5 | 0.9263 | 0.9025 | 2.63% | [0.90, 0.95] |
| 0.98 | -0.1 | 0.9584 (infeasible) | 0.9604 | -0.20% | [0.96, 0.98] |
| 0.98 | 0.0 | 0.9604 | 0.9604 | 0.00% | [0.96, 0.98] |
| 0.98 | 0.1 | 0.9624 | 0.9604 | 0.20% | [0.96, 0.98] |
| 0.98 | 0.2 | 0.9643 | 0.9604 | 0.41% | [0.96, 0.98] |
| 0.98 | 0.3 | 0.9663 | 0.9604 | 0.61% | [0.96, 0.98] |
| 0.98 | 0.5 | 0.9702 | 0.9604 | 1.02% | [0.96, 0.98] |

For heavy favorites the indicator variance p(1-p) is small, so even strong correlation moves the joint probability little in absolute terms (p=0.95, rho=0.3: edge +1.58%). Correlation edge is largest for mid-probability legs (p=0.8, rho=0.3: +7.50%). A combo market-maker who prices the joint correctly (ParlayMarket/LOPMM learn pairwise correlation [rana_2026_parlaymarket; moshrefi_2026_lopmm]) removes this edge; Davis, Dawson & Krieger find correlated same-game parlay opportunities in college football that books block by refusing such parlays [davis_dawson_krieger_2018].

### 8.1 k-leg ladder / basket with equicorrelated legs (one-factor Gaussian copula, Monte Carlo)

Positive dependence raises `P(all k win)` above `p^k` (good for a combo buyer if priced at the product) but also fattens the tail of multiple simultaneous losses for an A1 basket of favorites (the 'correlated slate' risk). n = 200,000 paths per row, seed fixed; Monte Carlo error on the rho=0 rows (edge ~0.1%, indicator corr within +/-0.03) shows the noise level.

| p | k | latent rho | P(all win) MC | p^k (indep.) | combo edge at product price | P(>=2 losses) | P(>=3 losses) | implied indicator corr |
|---|---|---|---|---|---|---|---|---|
| 0.9 | 5 | 0.0 | 0.5910 | 0.5905 | 0.1% | 0.0810 | 0.0086 | 0.011 |
| 0.9 | 5 | 0.1 | 0.6125 | 0.5905 | 3.7% | 0.0949 | 0.0165 | 0.034 |
| 0.9 | 5 | 0.3 | 0.6599 | 0.5905 | 11.8% | 0.1132 | 0.0351 | 0.134 |
| 0.9 | 5 | 0.6 | 0.7333 | 0.5905 | 24.2% | 0.1263 | 0.0642 | 0.330 |
| 0.9 | 10 | 0.0 | 0.3499 | 0.3487 | 0.3% | 0.2639 | 0.0708 | 0.000 |
| 0.9 | 10 | 0.1 | 0.4073 | 0.3487 | 16.8% | 0.2664 | 0.0974 | 0.039 |
| 0.9 | 10 | 0.3 | 0.5036 | 0.3487 | 44.4% | 0.2531 | 0.1294 | 0.125 |
| 0.9 | 10 | 0.6 | 0.6410 | 0.3487 | 83.8% | 0.2173 | 0.1451 | 0.330 |
| 0.95 | 5 | 0.0 | 0.7746 | 0.7738 | 0.1% | 0.0224 | 0.0013 | 0.027 |
| 0.95 | 5 | 0.1 | 0.7831 | 0.7738 | 1.2% | 0.0298 | 0.0030 | 0.042 |
| 0.95 | 5 | 0.3 | 0.8074 | 0.7738 | 4.3% | 0.0447 | 0.0102 | 0.117 |
| 0.95 | 5 | 0.6 | 0.8472 | 0.7738 | 9.5% | 0.0597 | 0.0259 | 0.260 |
| 0.95 | 10 | 0.0 | 0.5994 | 0.5987 | 0.1% | 0.0864 | 0.0118 | -0.025 |
| 0.95 | 10 | 0.1 | 0.6297 | 0.5987 | 5.2% | 0.1021 | 0.0235 | 0.014 |
| 0.95 | 10 | 0.3 | 0.6930 | 0.5987 | 15.7% | 0.1171 | 0.0468 | 0.070 |
| 0.95 | 10 | 0.6 | 0.7838 | 0.5987 | 30.9% | 0.1109 | 0.0666 | 0.275 |

## 9. Drawdown risk of fractional Kelly on favorites (Monte Carlo) vs ladder ruin

Sequential bets, q=0.95, 1,000 bets, 4,000 paths. `P(DD50)` = probability the bankroll ever falls to 50% of start within the 1,000 bets. Thorp's continuous approximation `0.5^(2/lambda - 1)` is an infinite-horizon bound, hence above the finite-horizon MC [thorp_2006_kelly].

| e | Kelly fraction lambda | f = lambda f* | P(DD50) MC | Thorp approx | median terminal multiple | mean terminal multiple |
|---|---|---|---|---|---|---|
| 0.5% | 1.0 | 0.0950 | 0.213 | 0.500 | 1.31 | 1.63 |
| 0.5% | 0.5 | 0.0475 | 0.014 | 0.125 | 1.21 | 1.27 |
| 0.5% | 0.25 | 0.0237 | 0.000 | 0.008 | 1.12 | 1.13 |
| 1.0% | 1.0 | 0.1900 | 0.368 | 0.500 | 3.08 | 6.58 |
| 1.0% | 0.5 | 0.0950 | 0.076 | 0.125 | 1.99 | 2.51 |
| 1.0% | 0.25 | 0.0475 | 0.001 | 0.008 | 1.49 | 1.59 |
| 2.0% | 1.0 | 0.3800 | 0.420 | 0.500 | 79 | 2.04e+03 |
| 2.0% | 0.5 | 0.1900 | 0.079 | 0.125 | 22.4 | 42.4 |
| 2.0% | 0.25 | 0.0950 | 0.002 | 0.008 | 5.69 | 6.69 |

Same edges under **mis-estimation**: if the true edge is 0 (market calibrated) but the bettor uses f* computed for e=1%, growth per bet becomes:

* full: f = 0.1900, g = -0.001083 per bet; half: f = 0.0950, g = -0.000253 per bet (negative: overbetting a phantom edge bleeds capital; [baker_mchale_2013; uhrin_sir_hubacek_2021]).

## 10. Reaching a target with a ring-fenced bankroll: bold vs timid play

Ross (1974) [ross_1974_gambling]: in a favourable game (p >= 1/2 at even odds) timid play maximises the probability of ever reaching a target; bold play is optimal only for sub-fair games. Here legs are favourable (e > 0) but odds are short (b = (1-q)/q), so the comparison is numeric. Probability that a ring-fenced bankroll reaches M = 10x **within N legs** (N = 45, 100, 300), q = 0.95, e = 1%, 20,000 paths:

| policy | N legs | P(reach 10x within N) | P(lose >= 90% at any time) |
|---|---|---|---|
| all-in ladder, f=1.000 | 45 | 0.1543 | 0.8457 |
| all-in ladder, f=1.000 | 100 | 0.1570 | 0.8429 |
| all-in ladder, f=1.000 | 300 | 0.1580 | 0.8419 |
| full Kelly, f=0.190 | 45 | 0.0000 | 0.0000 |
| full Kelly, f=0.190 | 100 | 0.0000 | 0.0000 |
| full Kelly, f=0.190 | 300 | 0.0026 | 0.0022 |
| half Kelly, f=0.095 | 45 | 0.0000 | 0.0000 |
| half Kelly, f=0.095 | 100 | 0.0000 | 0.0000 |
| half Kelly, f=0.095 | 300 | 0.0000 | 0.0000 |
| 2x Kelly, f=0.380 | 45 | 0.0000 | 0.0033 |
| 2x Kelly, f=0.380 | 100 | 0.0000 | 0.0301 |
| 2x Kelly, f=0.380 | 300 | 0.1331 | 0.1763 |

Exact check: the all-in ladder reaches 10x only by winning its first 45 legs, probability 0.1556; allowing more legs does not help an all-in bettor (one loss = ruin). Fractional Kelly trades speed for survival; over-betting Kelly raises the chance of a fast 10x only at the cost of a much higher bust rate.

## 11. Take-aways for Track A

1. Chaining legs does not create edge: ladder expectancy is `((1+e)/(1+c))^k - 1` -- positive iff each leg is net-positive. Edge must be established leg-by-leg (A1), then the ladder is merely a payoff-shaping wrapper.
2. For growth, sequential/simultaneous fractional Kelly on singles weakly dominates any parlay/ladder at fair pricing [grant_johnstone_kwon_2008; long_2026_parlay_kelly]; the ladder (f=1) has -inf expected log-wealth.
3. A 3x-20x synthetic long-shot from 90-98c legs needs 11-149 legs (section 5); at q=0.98 even 45 legs give only 2.48x. For a 10x target the hit rate is 11.0%-31.1% across the realistic grid cells, versus ~10% for a fairly priced 10x ticket; the excess is exactly the compounded per-leg edge (larger at q=0.98 where a 1% edge removes half of all upsets).
4. Taker fees in 0.05-rate categories cost 0.50% per leg at q=0.90 and 0.25% at q=0.95 (plus spread); measured favorite edges are +0.28% to +0.83% for >=90c on Polymarket [cardozo_rivero_2026_polymarket_flb] and small-positive above 70c on Kalshi [burgi_deng_whelan_2025_kalshi], so a taker ladder in 0.05-fee categories is likely -EV; maker entry or low-fee categories are a prerequisite.
5. Correlation edge on combos of heavy favorites is small in the two-leg case (p(1-p) is small) but compounds with k under common-factor dependence (section 8.1); it is exactly what combo quoters must price, and the same dependence raises A1 cluster-loss risk.
6. Time is the binding constraint for A1: a 0.5% net edge is 6.3% p.a. at a 30-day lock-up but 29.7% p.a. if redeployed weekly; the 10% hurdle needs >= 0.786% net edge per 30-day hold (section 7).

