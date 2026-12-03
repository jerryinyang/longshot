import math, random
p=[0.50,0.30,0.12,0.08]; q=[0.58,0.34,0.07,0.05]
def G(f):
    c=1-sum(f)
    if c<0 or min(f)<0: return -1e9
    return sum(pi*math.log(c+fi/qi) for pi,qi,fi in zip(p,q,f))
# closed form
order=sorted(range(4),key=lambda i:-p[i]/q[i]); S=[]
for i in order:
    T=S+[i]; R=(1-sum(p[j] for j in T))/(1-sum(q[j] for j in T))
    if p[i]/q[i]>R: S=T
R=(1-sum(p[j] for j in S))/(1-sum(q[j] for j in S))
f=[max(0,p[i]-q[i]*R) if i in S else 0 for i in range(4)]
print("S",S,"R",round(R,4),"f",[round(x,4) for x in f],"G",G(f))
best=f[:];bg=G(f);random.seed(0)
for _ in range(200000):
    g=[max(0,x+random.gauss(0,0.01)) for x in best]
    v=G(g)
    if v>bg: bg,best=v,g
print("search",[round(x,4) for x in best],bg)
print("single-bet kelly each:",[round(max(0,(pi-qi)/(1-qi)),4) for pi,qi in zip(p,q)])
