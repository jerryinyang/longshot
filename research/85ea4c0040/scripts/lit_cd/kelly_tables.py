import math
def g(f,p,q):  # expected log growth per bet, buy YES at q, fraction f of bankroll
    return p*math.log(1+f*(1-q)/q)+(1-p)*math.log(1-f)
def fstar(p,q): return max(0,(p-q)/(1-q))
print("== Kelly fraction and growth (per bet) ==")
for q,p in [(0.05,0.06),(0.05,0.075),(0.05,0.10),(0.10,0.12),(0.10,0.15),(0.20,0.25),(0.02,0.03)]:
    f=fstar(p,q); print(f"q={q} p={p} f*={f:.4f} g(f*)={g(f,p,q):.5f} g(f*/2)={g(f/2,p,q):.5f} g(f*/4)={g(f/4,p,q):.5f} edgeROI={p/q-1:.2f}")
print("== Overestimation: believe p_hat, true p ==")
for q,ph,pt in [(0.05,0.08,0.06),(0.05,0.08,0.05),(0.05,0.10,0.06),(0.05,0.10,0.05),(0.10,0.15,0.11)]:
    for c in (1,0.5,0.25):
        f=c*fstar(ph,q); print(f"q={q} p_hat={ph} p_true={pt} c={c} f={f:.4f} g_true={g(f,pt,q):.5f} (opt g={g(fstar(pt,q),pt,q):.5f})")
print("== Beta-posterior shrink: with n_eff pseudo-obs at market q, k model obs ==")
print("== Losing streaks ==")
for h in (0.02,0.05,0.10,0.25):
    L=[50,100,200]
    s=" ".join(f"P(>= {k} losses in a row at some point within 500 bets)" for k in [])
    exp_longest=lambda n: math.log(n*h)/(-math.log(1-h))
    print(f"h={h} P(lose next 20)={(1-h)**20:.3f} P(lose next 50)={(1-h)**50:.3f} P(lose next 100)={(1-h)**100:.4f} E[longest losing run in 500]~{exp_longest(500):.0f} in 1000~{exp_longest(1000):.0f}")
print("== Bets needed for t=2 on mean return (q price, true p) ==")
for q,p in [(0.05,0.06),(0.05,0.075),(0.10,0.12),(0.10,0.15),(0.20,0.24),(0.02,0.03)]:
    mu=p/q-1; sd=math.sqrt(p*(1-p))/q; n=(2*sd/mu)**2
    sk=(1-2*p)/math.sqrt(p*(1-p)); ku=(1-6*p*(1-p))/(p*(1-p))+3
    print(f"q={q} p={p} mean={mu:.3f} sd={sd:.2f} n_t2={n:.0f} skew={sk:.2f} kurt={ku:.1f} per-bet SR={mu/sd:.3f}")
print("== Monte Carlo drawdown: fixed fraction c*f*, 1000 bets ==")
import random
random.seed(1)
for q,p in [(0.05,0.075),(0.10,0.15)]:
    for c in (1,0.5,0.25):
        f=c*fstar(p,q); dd50=0; fin=[]
        for r in range(2000):
            w=1;pk=1;hit=False
            for i in range(1000):
                w*= (1+f*(1-q)/q) if random.random()<p else (1-f)
                pk=max(pk,w)
                if w<0.5*pk: hit=True
            dd50+=hit; fin.append(w)
        fin.sort()
        print(f"q={q} p={p} c={c} f={f:.4f} P(50% DD within 1000 bets)={dd50/2000:.2f} median W={fin[1000]:.2f} P(W<1)={sum(x<1 for x in fin)/2000:.2f}")
