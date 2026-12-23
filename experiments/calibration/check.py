"""Exact permutation distributions of a match count, checked against full enumeration. Standard library."""
import itertools as it, random, math, time, json, platform, sys
from collections import Counter
from functools import lru_cache
F=math.factorial
def valid(a,b):
    if len(a)!=len(b) or not a or not a[0] or any(len(z)!=len(a[0]) for z in (*a,*b)):
        raise ValueError('need nonempty equally sized sequences of fixed-size columns')
@lru_cache(None)
def rect(a,b):
    r=[1]
    for j in range(1,min(a,b)+1):
        r.append(r[-1]*(a-j+1)*(b-j+1)//j)
    return r
def full(a,b):
    valid(a,b)
    n=len(a); x=Counter(a); y=Counter(b); r=[1]
    for t in x.keys() & y.keys():
        v=rect(x[t],y[t]); z=[0]*(len(r)+len(v)-1)
        for i,u in enumerate(r):
            for j,w in enumerate(v): z[i+j]+=u*w
        r=z
    # Horner translation from (t-1) basis. Work downward in degree.
    d=len(r)-1; h=[0]*(n+1); h[0]=r[d]*F(n-d); f=F(n-d)
    for k in range(d-1,-1,-1):
        f*=n-k
        for j in range(d-k,0,-1):h[j]=h[j-1]-h[j]
        h[0]=r[k]*f-h[0]
    return h
def score(u,v):return sum(i==j for i,j in zip(u,v))
def cells(a,b):
    valid(a,b)
    n=len(a); m=len(a[0]); dp={0:Counter({0:1})}
    for v in b:
        nxt={}
        for mask,h in dp.items():
            for j,u in enumerate(a):
                if (mask>>j)&1:continue
                z=nxt.setdefault(mask|1<<j,Counter());w=score(u,v)
                for k,c in h.items():z[k+w]+=c
        dp=nxt
    return [dp[(1<<n)-1][k] for k in range(m*n+1)]
def brute(a,b):
    n=len(a); m=len(a[0]); h=[0]*(n+1); g=[0]*(m*n+1)
    for p in it.permutations(a):
        h[sum(u==v for u,v in zip(p,b))]+=1
        g[sum(score(u,v) for u,v in zip(p,b))]+=1
    return h,g
def test():
    rng=random.Random(8190);cases=perms=0
    for n,reps in enumerate([0,250,250,250,250,250,150,80,20]):
        for i in range(reps):
            m=1+i%4
            def draw():return [tuple(rng.randrange(1+(i//4)%4) for j in range(m)) for k in range(n)]
            a=draw();b=draw() if i%3 else rng.sample(a,n)
            h,g=brute(a,b)
            assert full(a,b)==h and cells(a,b)==g
            x,y=Counter(a),Counter(b)
            assert max(k for k,v in enumerate(h) if v)==sum((x&y).values())
            assert h[n]==(math.prod(map(F,x.values())) if x==y else 0)
            cases+=1;perms+=F(n)
    print(dict(cases=cases,permutations=perms),flush=True)
    out=[]
    for n in (100,500,1000):
        for q in (1,26,n):
            a=[(i%q,)*4 for i in range(n)]
            start=time.perf_counter();h=full(a,a);duration=time.perf_counter()-start
            assert min(h)>=0 and sum(h)==F(n) and h[-1]==math.prod(map(F,Counter(a).values()))
            assert sum(i*c for i,c in enumerate(h))==F(n-1)*sum(c*c for c in Counter(a).values())
            out.append([n,q,round(duration,6),max(h).bit_length()])
    print(json.dumps(dict(python=sys.version,platform=platform.platform(),cases=cases,permutations=perms,full_profile=out),indent=2))
if __name__=='__main__':test()
