"""Track A Stage 1 -- pillar C numerical verification (pure Python, no numpy).

Generates ../parlay_math.md (prose + every number in it) and ../raw/parlay_math_results.json.
Run:  python3 -I parlay_math.py
Notation: leg priced q (cost per $1 payout), true win prob p = q(1+e), edge e = p/q - 1.
Proportional all-in cost per leg c: effective price q(1+c).
"""
import json, math, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_MD = os.path.join(HERE, "..", "parlay_math.md")
OUT_JSON = os.path.join(HERE, "..", "raw", "parlay_math_results.json")
RES = {}

QS = [0.90, 0.95, 0.98]
ES = [0.005, 0.01, 0.02]
KS = [5, 10, 25, 45]
TARGETS = [3, 5, 10, 20]


def ladder(q, e, k, c=0.0):
    """k-leg sequential all-in ladder, stake 1. Returns dict of exact moments."""
    p = q * (1 + e)
    assert p < 1, (q, e)
    mult = (1.0 / (q * (1 + c))) ** k          # payout multiple if all legs win
    ph = p ** k                                # hit probability
    ev = ph * mult                             # expected terminal multiple
    var = ph * mult ** 2 - ev ** 2
    return dict(p=p, mult=mult, p_hit=ph, exp_multiple=ev, expectancy=ev - 1,
                sd=math.sqrt(max(var, 0.0)), p_ruin=1 - ph)


def kelly_single(q, e):
    p = q * (1 + e)
    b = 1 / q - 1                              # net odds per $ staked
    f = (p - q) / (1 - q)                      # = (b p - (1-p))/b
    return p, b, f


def g_single(p, b, f):
    """expected log growth of one bet with fraction f."""
    if f >= 1:
        return -math.inf
    return p * math.log(1 + f * b) + (1 - p) * math.log(1 - f)


def g_simul(p, b, f, k):
    """expected log growth of k identical independent legs bet simultaneously, fraction f on each."""
    if k * f >= 1:
        return -math.inf
    tot = 0.0
    for j in range(k + 1):
        w = math.comb(k, j) * p ** j * (1 - p) ** (k - j)
        tot += w * math.log(1 + f * (j * b - (k - j)))
    return tot


def golden_max(fun, lo, hi, it=200):
    gr = (math.sqrt(5) - 1) / 2
    a, b_ = lo, hi
    c_ = b_ - gr * (b_ - a); d = a + gr * (b_ - a)
    for _ in range(it):
        if fun(c_) > fun(d):
            b_ = d
        else:
            a = c_
        c_ = b_ - gr * (b_ - a); d = a + gr * (b_ - a)
    x = (a + b_) / 2
    return x, fun(x)


def ladder_legs_for_target(q, M, c=0.0):
    return math.ceil(math.log(M) / math.log(1 / (q * (1 + c))))


def mc_kelly_paths(q, e, frac, n_bets, n_paths, seed, dd=0.5):
    """Fraction `frac` of full Kelly, sequential, n_bets. Returns P(ever <= dd*start), median, mean terminal."""
    rnd = random.Random(seed)
    p, b, fstar = kelly_single(q, e)
    f = frac * fstar
    hits, terms = 0, []
    up, dn = math.log(1 + f * b), math.log(1 - f)
    lim = math.log(dd)
    for _ in range(n_paths):
        lw, hit = 0.0, False
        for _ in range(n_bets):
            lw += up if rnd.random() < p else dn
            if lw <= lim:
                hit = True
        hits += hit
        terms.append(lw)
    terms.sort()
    return dict(p_dd=hits / n_paths, median_multiple=math.exp(terms[n_paths // 2]),
                mean_multiple=sum(math.exp(t) for t in terms) / n_paths)


def norm_ppf(u):
    # Acklam's rational approximation (abs err < 1.2e-9 after one Newton step not needed here)
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    pl = 0.02425
    if u < pl:
        x = math.sqrt(-2 * math.log(u)); return (((((c[0]*x+c[1])*x+c[2])*x+c[3])*x+c[4])*x+c[5]) / ((((d[0]*x+d[1])*x+d[2])*x+d[3])*x+1)
    if u > 1 - pl:
        x = math.sqrt(-2 * math.log(1 - u)); return -(((((c[0]*x+c[1])*x+c[2])*x+c[3])*x+c[4])*x+c[5]) / ((((d[0]*x+d[1])*x+d[2])*x+d[3])*x+1)
    x = u - 0.5; r = x * x
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*x / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


def mc_copula(p, k, rho_latent, n, seed):
    """One-factor Gaussian copula, equicorrelated latent rho. Returns P(all win), P(>=1 loss), P(>=2 losses), P(>=3 losses), indicator corr."""
    rnd = random.Random(seed)
    thr = norm_ppf(p)                 # leg wins if latent < thr
    a, s = math.sqrt(rho_latent), math.sqrt(1 - rho_latent)
    allw = ge2 = ge3 = 0
    pair_both = 0
    for _ in range(n):
        z = rnd.gauss(0, 1)
        losses = 0; w0 = w1 = None
        for i in range(k):
            win = (a * z + s * rnd.gauss(0, 1)) < thr
            if i == 0: w0 = win
            if i == 1: w1 = win
            losses += (not win)
        allw += losses == 0; ge2 += losses >= 2; ge3 += losses >= 3
        pair_both += (w0 and w1)
    pab = pair_both / n
    rho_ind = (pab - p * p) / (p * (1 - p))
    return dict(p_all_win=allw / n, p_ge2_losses=ge2 / n, p_ge3_losses=ge3 / n,
                p_both_first_two=pab, implied_indicator_corr=rho_ind)


def fmt(x, nd=4):
    return f"{x:.{nd}f}"


def pct(x, nd=2):
    return f"{100 * x:.{nd}f}%"


L = []  # markdown lines
W = L.append

W("# Parlay & Synthetic Long-Shot Math (Track A, pillar C)\n")
W("_Every number in this file is produced by `scripts/parlay_math.py` (pure Python; Monte Carlo seeds fixed). "
  "Re-run the script to regenerate this file. Raw values: `raw/parlay_math_results.json`._\n")
W("Source ids in brackets refer to `literature_matrix.csv`.\n")

# ---------------------------------------------------------------- 1. definitions
W("## 1. Set-up and notation\n")
W("* A leg is a binary token bought at price `q` that pays 1 if it wins. True win probability `p`; edge `e = p/q - 1` "
  "(so `p = q(1+e)`). Return on a winning leg is `1/q - 1`; Kelly net odds `b = (1-q)/q`.")
W("* Costs are modelled as a proportional surcharge `c` on the entry price (effective price `q(1+c)`). On Polymarket a taker pays "
  "`fee = C x feeRate x p x (1-p)` per C shares [polymarket_docs_fees], i.e. `c_fee = feeRate x (1-q)` per $ of notional; "
  "a half-spread `h` (in price units) adds `c_spread = h/q`. Makers pay no fee.")
W("* **(a) Fractional Kelly on singles** -- stake `lambda f*` of bankroll on each leg, `f* = (p-q)/(1-q)` "
  "(Kelly for a binary contract; equivalently `(p - q)/(1 - q)` as in [beygelzimer_langford_pennock_2012]).")
W("* **(b) Sequential all-in ladder** -- stake S, roll the entire proceeds into the next leg k times (\"synthetic parlay\", zero combo vig).")
W("* **(c) Simultaneous combo** -- one k-leg conjunction contract bought at a quoted price (Polymarket Combos RFQ [polymarket_docs_combos], "
  "Kalshi multivariate events [kalshi_docs_multivariate]) or a set of simultaneous singles.\n")

# ---------------------------------------------------------------- 2. formulas
W("## 2. Closed forms\n")
W("**Ladder (b), stake 1, k independent legs:**\n")
W("```text")
W("payout multiple   M_k   = (1 / (q(1+c)))^k")
W("hit probability   P_k   = p^k = q^k (1+e)^k")
W("expected multiple E     = P_k M_k = ((1+e)/(1+c))^k        -> expectancy ((1+e)/(1+c))^k - 1")
W("variance          Var   = P_k M_k^2 - E^2 = E^2 (1/P_k - 1)")
W("ruin probability        = 1 - p^k   (stake lost with certainty unless every leg wins)")
W("E[log terminal]         = -infinity  (any positive probability of 0)")
W("legs for target M       k_M = ceil( ln M / ln(1/(q(1+c))) )")
W("```\n")
W("Break-even: the ladder has positive expectancy iff `(1+e) > (1+c)`, i.e. **per-leg cost c must be below per-leg edge e** -- "
  "the same condition as for a single leg; chaining neither creates nor destroys edge, it exponentiates it: "
  "expectancy ~ k(e-c) for small k(e-c) and ~ exp(k(e-c)) - 1 in general. Because P_k = q^k(1+e)^k, the hit rate collapses geometrically.\n")
W("**Kelly on one leg (a):** `g(f) = p ln(1 + f b) + (1-p) ln(1-f)`, maximised at `f* = (p-q)/(1-q)`; small-edge approximation "
  "`g* ~ (p-q)^2 / (2 q (1-q))` per bet [thorp_2006_kelly; maclean_thorp_ziemba_2010]. Thorp's continuous approximation for fraction `lambda` of Kelly: "
  "`P(wealth ever falls to x of start) = x^(2/lambda - 1)` and growth `g(lambda f*) ~ (2 lambda - lambda^2) g*`.\n")
W("**Simultaneous independent singles (a, simultaneous):** with k identical legs open at once and fraction f on each, "
  "`G_k(f) = sum_j C(k,j) p^j (1-p)^(k-j) ln(1 + f(j b - (k-j)))`, optimised numerically (Whitrow-type allocation [whitrow_2007]).\n")

# ---------------------------------------------------------------- 3. growth-optimality equivalence
W("## 3. The standard growth-optimality result (why parlaying is never growth-superior)\n")
W("Grant, Johnstone & Kwon (2008) [grant_johnstone_kwon_2008] show that with multiplicative parlay payouts a Kelly bettor obtains "
  "**the same terminal wealth in every state** by (i) betting the legs sequentially with Kelly fractions or (ii) holding at time 0 the "
  "simultaneous portfolio of singles + all parlays implied by expanding the product of the sequential wealth factors. "
  "Long (2026) [long_2026_parlay_kelly] proves the general version: the simultaneous log-optimal portfolio over singles, doubles, ... "
  "is the outer product of one-event Kelly strategies (wealth factorises across events), and forbidding parlays costs only O(eps^4) growth "
  "in a low-edge regime. Consequences:\n")
W("1. A parlay (combo) at **fair multiplicative pricing** adds nothing to a log-utility (growth) investor beyond sequential Kelly singles.")
W("2. The all-in ladder is the parlay with stake fraction 1 at every step -- the `f = 1` corner, which has `E[log W] = -inf` whenever any leg can lose. "
  "It is growth-dominated by any fractional-Kelly policy on the same legs [maclean_ziemba_blazenko_1992; samuelson_1971_fallacy].")
W("3. A ladder is only rational as a **ring-fenced lottery ticket**: bounded loss S, convex upside. Its EV is identical in sign to the "
  "single-leg edge net of costs; it does not manufacture EV.\n")

# numeric check of the decomposition for k=2
q0, e0 = 0.95, 0.01
p0, b0, f0 = kelly_single(q0, e0)
seq = {}
port = {(1 - f0) ** 2: "cash", (1 - f0) * f0: "single A", f0 * (1 - f0): "single B", f0 * f0: "parlay AB"}
stakes = dict(cash=(1 - f0) ** 2, sA=(1 - f0) * f0, sB=(1 - f0) * f0, pAB=f0 * f0)
max_err = 0.0
rows = []
for xa in (1, 0):
    for xb in (1, 0):
        w_seq = (1 - f0 + f0 * xa / q0) * (1 - f0 + f0 * xb / q0)
        w_port = stakes["cash"] + stakes["sA"] * xa / q0 + stakes["sB"] * xb / q0 + stakes["pAB"] * xa * xb / q0 ** 2
        max_err = max(max_err, abs(w_seq - w_port))
        rows.append((xa, xb, w_seq, w_port))
RES["decomposition_check"] = dict(q=q0, e=e0, f_star=f0, stakes=stakes, max_abs_err=max_err)
W(f"_Numerical check (q={q0}, e={pct(e0,1)}, f*={fmt(f0)}):_ sequential Kelly on two legs equals the time-0 portfolio "
  f"cash {fmt(stakes['cash'])}, single A {fmt(stakes['sA'])}, single B {fmt(stakes['sB'])}, parlay AB {fmt(stakes['pAB'])} "
  f"(stakes sum to {fmt(sum(stakes.values()))}); max |difference| in terminal wealth across the 4 states = {max_err:.2e}.\n")
W("| A wins | B wins | W sequential Kelly | W singles+parlay portfolio |")
W("|---|---|---|---|")
for xa, xb, a_, b_ in rows:
    W(f"| {xa} | {xb} | {fmt(a_,6)} | {fmt(b_,6)} |")
W("")

# ---------------------------------------------------------------- 4. grid
W("## 4. Worked grid: ladder vs Kelly for q in {0.90, 0.95, 0.98}, e in {0.5%, 1%, 2%}, k in {5, 10, 25, 45}\n")
W("Zero cost (c = 0). `M` = payout multiple, `P_hit` = p^k, `EV` = expectancy of the ladder stake. "
  "`g*` = full-Kelly expected log growth per leg; `k*g*` = Kelly log-growth over the same k legs (sequential); "
  "`G_k` = simultaneous-Kelly log growth if all k legs are open at once (optimal common fraction f_sim on each leg, subject to the no-leverage budget k*f_sim < 1; where f_sim = 0.999/k the budget binds, which is why G_k < k*g* for large k or large edges). Rows with q=0.98, e=2% imply p=0.9996 and are shown only for completeness.\n")
W("| q | e | p | f* (Kelly) | g* per leg | k | M=(1/q)^k | P_hit=p^k | ladder EV | ladder ruin | k*g* (seq Kelly) | f_sim | G_k (simul Kelly) |")
W("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
grid = []
for q in QS:
    for e in ES:
        p, b, fs = kelly_single(q, e)
        gs = g_single(p, b, fs)
        for k in KS:
            ld = ladder(q, e, k)
            fsim, Gk = golden_max(lambda f: g_simul(p, b, f, k), 0.0, min(fs, 0.999 / k))
            rec = dict(q=q, e=e, p=p, f_star=fs, g_star=gs, k=k, M=ld["mult"], p_hit=ld["p_hit"],
                       ladder_ev=ld["expectancy"], ladder_sd=ld["sd"], ladder_ruin=ld["p_ruin"],
                       seq_kelly_log=k * gs, f_sim=fsim, G_sim=Gk)
            grid.append(rec)
            W(f"| {q:.2f} | {pct(e,1)} | {fmt(p)} | {fmt(fs)} | {gs:.6f} | {k} | {ld['mult']:.2f}x | {pct(ld['p_hit'],1)} | "
              f"{pct(ld['expectancy'],1)} | {pct(ld['p_ruin'],1)} | {k*gs:.4f} | {fmt(fsim)} | {Gk:.4f} |")
RES["grid"] = grid
W("")
g95 = [r for r in grid if r["q"] == 0.95 and r["e"] == 0.01 and r["k"] == 10][0]
W(f"Reading (q=0.95, e=1%, k=10): the ladder pays {g95['M']:.2f}x with probability {pct(g95['p_hit'],1)}; "
  f"its expectancy is {pct(g95['ladder_ev'],1)} (= 1.01^10 - 1) but it loses the whole stake {pct(g95['ladder_ruin'],1)} of the time. "
  f"Full Kelly bets f* = {fmt(g95['f_star'])} of bankroll per leg and compounds log-wealth by {g95['seq_kelly_log']:.4f} over the same 10 legs "
  f"(x{math.exp(g95['seq_kelly_log']):.4f} median-type growth), never risking ruin. "
  f"Note f* is large (Kelly is aggressive on favorites because b is small) -- in practice fractional Kelly with per-event caps is used.\n")

# ---------------------------------------------------------------- 5. target payouts
W("## 5. Ladder length needed for target payouts 3x-20x and the probability of getting there\n")
W("`k_M` = legs needed (zero cost). `P_hit` and `EV` at that k. `legs_Kelly_med` = number of legs a full-Kelly (and half-Kelly) bettor needs for the "
  "*median-path* bankroll to reach the same multiple, `ln M / g(lambda f*)` (Ethier: Kelly maximises the median fortune and minimises expected time to a goal [ethier_2004_median; breiman_1961]).\n")
W("| q | e | target M | k_M | actual (1/q)^k_M | P_hit | ladder EV | legs to M, full Kelly median | legs to M, half Kelly median |")
W("|---|---|---|---|---|---|---|---|---|")
tgt = []
for q in QS:
    for e in ES:
        p, b, fs = kelly_single(q, e)
        gfull = g_single(p, b, fs); ghalf = g_single(p, b, 0.5 * fs)
        for M in TARGETS:
            k = ladder_legs_for_target(q, M)
            ld = ladder(q, e, k)
            rec = dict(q=q, e=e, M=M, k=k, mult=ld["mult"], p_hit=ld["p_hit"], ev=ld["expectancy"],
                       legs_full=math.log(M) / gfull, legs_half=math.log(M) / ghalf)
            tgt.append(rec)
            W(f"| {q:.2f} | {pct(e,1)} | {M}x | {k} | {ld['mult']:.2f}x | {pct(ld['p_hit'],2)} | {pct(ld['expectancy'],1)} | "
              f"{rec['legs_full']:.0f} | {rec['legs_half']:.0f} |")
RES["targets"] = tgt
W("")
r_ = [r for r in tgt if r["q"] == 0.95 and r["e"] == 0.01 and r["M"] == 10][0]
W(f"Reading: at q=0.95 a 10x synthetic long shot needs {r_['k']} legs and hits {pct(r_['p_hit'],2)} of the time even with a genuine 1% edge per leg "
  f"(a market-implied 10x ticket would hit ~10%); expectancy {pct(r_['ev'],1)}. The same edge compounded by full Kelly reaches 10x on the median path in "
  f"~{r_['legs_full']:.0f} legs with no ruin. **Long ladders on high-q legs (q=0.98) cannot reach 3x within 45 legs** "
  f"(needs {[r for r in tgt if r['q']==0.98 and r['M']==3][0]['k']} legs).\n")

# ---------------------------------------------------------------- 6. costs
W("## 6. Break-even under per-leg cost c\n")
W("Polymarket taker fee per $ notional at price q: `c_fee = feeRate x (1-q)` [polymarket_docs_fees]. Examples computed below; "
  "spread cost of crossing a one-tick half-spread h: `c = h/q`.\n")
W("| q | c_fee @ feeRate 0.05 | c_fee @ 0.01 | c for h = 0.005 (half of 1c tick) | c for h = 0.0005 (half of 0.1c tick) |")
W("|---|---|---|---|---|")
fee_rows = []
for q in [0.80, 0.85, 0.90, 0.95, 0.98, 0.99, 0.995]:
    r = dict(q=q, fee05=0.05 * (1 - q), fee01=0.01 * (1 - q), h005=0.005 / q, h0005=0.0005 / q)
    fee_rows.append(r)
    W(f"| {q} | {pct(r['fee05'],3)} | {pct(r['fee01'],3)} | {pct(r['h005'],3)} | {pct(r['h0005'],3)} |")
RES["fees"] = fee_rows
W("")
W("Ladder expectancy `((1+e)/(1+c))^k - 1` for q-independent proportional cost c (rows) and edge e (columns), k = 10 and k = 25:\n")
cost_rows = []
for k in (10, 25):
    W(f"**k = {k}**\n")
    W("| c per leg | " + " | ".join(f"e={pct(e,1)}" for e in ES) + " |")
    W("|---|" + "---|" * len(ES))
    for c in (0.0, 0.0025, 0.005, 0.01, 0.02):
        vals = [((1 + e) / (1 + c)) ** k - 1 for e in ES]
        cost_rows.append(dict(k=k, c=c, ev=vals))
        W(f"| {pct(c,2)} | " + " | ".join(pct(v, 1) for v in vals) + " |")
    W("")
RES["cost_grid"] = cost_rows
W("Rule: **the ladder is +EV iff every leg is +EV after its own cost** (c < e). A taker ladder at q=0.90 in a 0.05-fee category pays "
  f"{pct(0.05*0.10,2)} per leg in fees alone, which wipes out a 0.5% edge; maker entry (zero fee) or 0.01-fee categories are needed.\n")

# native combo vs synthetic ladder fees
W("### 6.1 Native combo fee vs synthetic ladder fee (Polymarket)\n")
W("Combos are charged the Combos taker rate 0.05 on the combo price regardless of leg categories [polymarket_docs_fees]. A k-leg combo priced at "
  "`Q = q^k` pays fee/notional `0.05 (1-Q)`; a synthetic taker ladder pays `0.05(1-q)` (or `0.01(1-q)`) on each of k legs, compounding. "
  "This ignores the RFQ quoter's spread (unknown; it must be measured in Stage 2).\n")
W("| q | k | combo price q^k | combo taker fee / notional | ladder fees compounded (0.05 legs) | ladder fees compounded (0.01 legs) |")
W("|---|---|---|---|---|---|")
combo_fee = []
for q in (0.90, 0.95):
    for k in (2, 3, 5, 10):
        Q = q ** k
        cf = 0.05 * (1 - Q)
        l5 = (1 + 0.05 * (1 - q)) ** k - 1
        l1 = (1 + 0.01 * (1 - q)) ** k - 1
        combo_fee.append(dict(q=q, k=k, Q=Q, combo_fee=cf, ladder05=l5, ladder01=l1))
        W(f"| {q} | {k} | {fmt(Q)} | {pct(cf,2)} | {pct(l5,2)} | {pct(l1,2)} |")
RES["combo_vs_ladder_fees"] = combo_fee
W("")
W("The fee on a combo is levied once on a lower price (larger 1-Q), so for k>=2 it is comparable to or larger than the compounded per-leg fees; "
  "the combo's real cost driver will be the RFQ quote's margin over the product of leg mids (bookmaker parlay margins compound per leg "
  "[cortis_2015_accumulators; newall_2015_bookies]).\n")

# ---------------------------------------------------------------- 7. annualised yield
W("## 7. Capital-time: per-leg edge vs annualised yield (A1 hurdle 10%/yr)\n")
W("A favorite held d days from entry to redemption (including UMA settlement lag) with net edge e_net yields `(1+e_net)^(365/d) - 1` if capital is redeployed continuously. "
  "Compare with ~3.7-4.0% USDC/T-bill benchmarks [ust_fiscaldata_bill_rates; defillama_usdc_lending] and Polymarket's 3.25% holding reward on a few long-dated events "
  "[polymarket_holding_rewards].\n")
W("| net edge per trade | d = 1 day | d = 3 | d = 7 | d = 30 | d = 90 | d = 365 |")
W("|---|---|---|---|---|---|---|")
ann = []
for en in (0.001, 0.0025, 0.005, 0.01, 0.02):
    vals = [(1 + en) ** (365 / d) - 1 for d in (1, 3, 7, 30, 90, 365)]
    ann.append(dict(e_net=en, apy=vals))
    W(f"| {pct(en,2)} | " + " | ".join(("{:,.0f}%".format(100*v) if v > 10 else pct(v,1)) for v in vals) + " |")
RES["annualised"] = ann
W("")
need = {d: (1.10) ** (d / 365) - 1 for d in (1, 3, 7, 30, 90, 365)}
RES["edge_needed_for_10pct"] = need
W("Net edge per trade required to clear a 10% annualised hurdle with continuous redeployment: " +
  ", ".join(f"{d}d: {pct(v,3)}" for d, v in need.items()) +
  ". Long-dated 95c contracts (Gebele & Matthes' 'settlement wedge' [gebele_matthes_2026_lockup]) can show large raw 'edges' that are mostly time value, "
  "while sub-week favorites need only small net edges -- if capacity and utilisation allow continuous redeployment.\n")

# ---------------------------------------------------------------- 8. correlation
W("## 8. Correlation: fair combo price vs product-of-marginals\n")
W("For two legs with marginals pA, pB and indicator (Pearson) correlation rho: "
  "`P(A and B) = pA pB + rho sqrt(pA(1-pA) pB(1-pB))`, feasible only within the Frechet bounds "
  "`max(0, pA+pB-1) <= P(A and B) <= min(pA, pB)`. If a combo (or a pair of synthetic legs) is priced at the product of leg prices "
  "`qA qB`, the correlation edge for the combo buyer is `P(A and B)/(qA qB) - 1`. Max rho for equal marginals p is 1 (P = p); for p=0.9 the "
  "independent product is 0.81, the comonotone bound 0.90.\n")
W("| pA = pB | rho | P(A and B) | product pA pB | combo edge if priced at product | Frechet bounds [lo, hi] |")
W("|---|---|---|---|---|---|")
corr_rows = []
for p in (0.80, 0.90, 0.95, 0.98):
    for rho in (-0.1, 0.0, 0.1, 0.2, 0.3, 0.5):
        pab = p * p + rho * p * (1 - p)
        lo, hi = max(0, 2 * p - 1), p
        feas = lo - 1e-12 <= pab <= hi + 1e-12
        rec = dict(p=p, rho=rho, pab=pab, prod=p * p, edge=pab / (p * p) - 1, feasible=feas, upper=hi)
        corr_rows.append(rec)
        W(f"| {p} | {rho} | {fmt(pab)}{'' if feas else ' (infeasible)'} | {fmt(p*p)} | {pct(rec['edge'],2)} | [{lo:.2f}, {hi}] |")
RES["correlation_pairs"] = corr_rows
W("")
W("For heavy favorites the indicator variance p(1-p) is small, so even strong correlation moves the joint probability little in absolute terms "
  "(p=0.95, rho=0.3: edge +" + pct([r for r in corr_rows if r['p']==0.95 and r['rho']==0.3][0]['edge'],2) + "). "
  "Correlation edge is largest for mid-probability legs (p=0.8, rho=0.3: +" + pct([r for r in corr_rows if r['p']==0.8 and r['rho']==0.3][0]['edge'],2) + "). "
  "A combo market-maker who prices the joint correctly (ParlayMarket/LOPMM learn pairwise correlation [rana_2026_parlaymarket; moshrefi_2026_lopmm]) "
  "removes this edge; Davis, Dawson & Krieger find correlated same-game parlay opportunities in college football that books block by refusing such parlays "
  "[davis_dawson_krieger_2018].\n")

W("### 8.1 k-leg ladder / basket with equicorrelated legs (one-factor Gaussian copula, Monte Carlo)\n")
W("Positive dependence raises `P(all k win)` above `p^k` (good for a combo buyer if priced at the product) but also fattens the tail of "
  "multiple simultaneous losses for an A1 basket of favorites (the 'correlated slate' risk). n = 200,000 paths per row, seed fixed; Monte Carlo error on the rho=0 rows (edge ~0.1%, indicator corr within +/-0.03) shows the noise level.\n")
W("| p | k | latent rho | P(all win) MC | p^k (indep.) | combo edge at product price | P(>=2 losses) | P(>=3 losses) | implied indicator corr |")
W("|---|---|---|---|---|---|---|---|---|")
cop = []
seed = 7
for p in (0.90, 0.95):
    for k in (5, 10):
        for rl in (0.0, 0.1, 0.3, 0.6):
            seed += 1
            r = mc_copula(p, k, rl, 200_000, seed)
            r.update(p=p, k=k, rho_latent=rl, p_indep=p ** k, edge=r["p_all_win"] / p ** k - 1)
            cop.append(r)
            W(f"| {p} | {k} | {rl} | {fmt(r['p_all_win'])} | {fmt(p**k)} | {pct(r['edge'],1)} | {fmt(r['p_ge2_losses'])} | {fmt(r['p_ge3_losses'])} | {r['implied_indicator_corr']:.3f} |")
RES["copula"] = cop
W("")

# ---------------------------------------------------------------- 9. ruin / drawdown
W("## 9. Drawdown risk of fractional Kelly on favorites (Monte Carlo) vs ladder ruin\n")
W("Sequential bets, q=0.95, 1,000 bets, 4,000 paths. `P(DD50)` = probability the bankroll ever falls to 50% of start within the 1,000 bets. "
  "Thorp's continuous approximation `0.5^(2/lambda - 1)` is an infinite-horizon bound, hence above the finite-horizon MC [thorp_2006_kelly].\n")
W("| e | Kelly fraction lambda | f = lambda f* | P(DD50) MC | Thorp approx | median terminal multiple | mean terminal multiple |")
W("|---|---|---|---|---|---|---|")
mc_rows = []
sd = 100
for e in (0.005, 0.01, 0.02):
    p, b, fs = kelly_single(0.95, e)
    for lam in (1.0, 0.5, 0.25):
        sd += 1
        r = mc_kelly_paths(0.95, e, lam, 1000, 4000, sd)
        thorp = 0.5 ** (2 / lam - 1)
        r.update(e=e, lam=lam, f=lam * fs, thorp=thorp)
        mc_rows.append(r)
        W(f"| {pct(e,1)} | {lam} | {fmt(lam*fs)} | {fmt(r['p_dd'],3)} | {fmt(thorp,3)} | {r['median_multiple']:.3g} | {r['mean_multiple']:.3g} |")
RES["kelly_mc"] = mc_rows
W("")
W("Same edges under **mis-estimation**: if the true edge is 0 (market calibrated) but the bettor uses f* computed for e=1%, growth per bet becomes:\n")
p_true = 0.95
_, b_, f_wrong = kelly_single(0.95, 0.01)
g_wrong = g_single(p_true, b_, f_wrong)
g_wrong_half = g_single(p_true, b_, 0.5 * f_wrong)
RES["misestimation"] = dict(f_used=f_wrong, g_full=g_wrong, g_half=g_wrong_half)
W(f"* full: f = {fmt(f_wrong)}, g = {g_wrong:.6f} per bet; half: f = {fmt(0.5*f_wrong)}, g = {g_wrong_half:.6f} per bet "
  "(negative: overbetting a phantom edge bleeds capital; [baker_mchale_2013; uhrin_sir_hubacek_2021]).\n")

# ---------------------------------------------------------------- 10. target-reaching
W("## 10. Reaching a target with a ring-fenced bankroll: bold vs timid play\n")
W("Ross (1974) [ross_1974_gambling]: in a favourable game (p >= 1/2 at even odds) timid play maximises the probability of ever reaching a target; "
  "bold play is optimal only for sub-fair games. Here legs are favourable (e > 0) but odds are short (b = (1-q)/q), so the comparison is numeric. "
  "Probability that a ring-fenced bankroll reaches M = 10x **within N legs** (N = 45, 100, 300), q = 0.95, e = 1%, 20,000 paths:\n")
W("| policy | N legs | P(reach 10x within N) | P(lose >= 90% at any time) |")
W("|---|---|---|---|")


def mc_reach(q, e, f, N, M, n, seed):
    rnd = random.Random(seed)
    p = q * (1 + e); b = 1 / q - 1
    reach = bust = 0
    for _ in range(n):
        w = 1.0; hitm = hitb = False
        for _ in range(N):
            w = w * (1 + f * b) if rnd.random() < p else w * (1 - f)
            if w >= M: hitm = True; break
            if w <= 0.1: hitb = True
            if w <= 0: break
        reach += hitm; bust += hitb
    return reach / n, bust / n


reach_rows = []
p95, b95, f95 = kelly_single(0.95, 0.01)
sd = 500
for name, f in (("all-in ladder", 1.0), ("full Kelly", f95), ("half Kelly", 0.5 * f95), ("2x Kelly", min(2 * f95, 0.99))):
    for N in (45, 100, 300):
        sd += 1
        pr, pb = mc_reach(0.95, 0.01, f, N, 10, 20_000, sd)
        reach_rows.append(dict(policy=name, f=f, N=N, p_reach=pr, p_bust90=pb))
        W(f"| {name}, f={fmt(f,3)} | {N} | {fmt(pr)} | {fmt(pb)} |")
RES["reach"] = reach_rows
W("")
lad_exact = (0.95 * 1.01) ** ladder_legs_for_target(0.95, 10)
W(f"Exact check: the all-in ladder reaches 10x only by winning its first {ladder_legs_for_target(0.95,10)} legs, probability {fmt(lad_exact)}; "
  "allowing more legs does not help an all-in bettor (one loss = ruin). Fractional Kelly trades speed for survival; "
  "over-betting Kelly raises the chance of a fast 10x only at the cost of a much higher bust rate.\n")

# ---------------------------------------------------------------- 11. summary
W("## 11. Take-aways for Track A\n")
W("1. Chaining legs does not create edge: ladder expectancy is `((1+e)/(1+c))^k - 1` -- positive iff each leg is net-positive. "
  "Edge must be established leg-by-leg (A1), then the ladder is merely a payoff-shaping wrapper.")
W("2. For growth, sequential/simultaneous fractional Kelly on singles weakly dominates any parlay/ladder at fair pricing "
  "[grant_johnstone_kwon_2008; long_2026_parlay_kelly]; the ladder (f=1) has -inf expected log-wealth.")
kmin = min(r["k"] for r in tgt); kmax = max(r["k"] for r in tgt)
m98 = [r for r in grid if r["q"] == 0.98 and r["k"] == 45][0]["M"]
h10 = [r["p_hit"] for r in tgt if r["M"] == 10 and not (r["q"] == 0.98 and r["e"] == 0.02)]
W(f"3. A 3x-20x synthetic long-shot from 90-98c legs needs {kmin}-{kmax} legs (section 5); at q=0.98 even 45 legs give only {m98:.2f}x. "
  f"For a 10x target the hit rate is {pct(min(h10),1)}-{pct(max(h10),1)} across the realistic grid cells, versus ~10% for a fairly priced 10x ticket; the excess is exactly the compounded per-leg edge (larger at q=0.98 where a 1% edge removes half of all upsets).")
W(f"4. Taker fees in 0.05-rate categories cost {pct(0.05*0.10,2)} per leg at q=0.90 and {pct(0.05*0.05,2)} at q=0.95 (plus spread); measured favorite edges are "
  "+0.28% to +0.83% for >=90c on Polymarket [cardozo_rivero_2026_polymarket_flb] and small-positive above 70c on Kalshi [burgi_deng_whelan_2025_kalshi], "
  "so a taker ladder in 0.05-fee categories is likely -EV; maker entry or low-fee categories are a prerequisite.")
W("5. Correlation edge on combos of heavy favorites is small in the two-leg case (p(1-p) is small) but compounds with k under common-factor dependence (section 8.1); "
  "it is exactly what combo quoters must price, and the same dependence raises A1 cluster-loss risk.")
a30 = (1.005) ** (365 / 30) - 1; a7 = (1.005) ** (365 / 7) - 1
W(f"6. Time is the binding constraint for A1: a 0.5% net edge is {pct(a30,1)} p.a. at a 30-day lock-up but {pct(a7,1)} p.a. if redeployed weekly; "
  "the 10% hurdle needs >= 0.786% net edge per 30-day hold (section 7).\n")

os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
json.dump(RES, open(OUT_JSON, "w"), indent=1, default=float)
open(OUT_MD, "w").write("\n".join(L) + "\n")
print("wrote", OUT_MD, "and", OUT_JSON)
