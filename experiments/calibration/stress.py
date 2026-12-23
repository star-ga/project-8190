"""Exact search over cyclic alignments of two independent Markov sequences."""
from collections import Counter,defaultdict
from fractions import Fraction as Q
from math import comb
from check import full
import json
def boundary(hist):
    remain=Q(sum(hist.values()),20);out={}
    for s,k in sorted(hist.items(),reverse=True):
        out[s]=min(Q(1),remain/k)
        remain-=out[s]*k
    assert remain==0
    return out
def run(n):
    mask=(1<<n)-1
    def flips(x):return ((x^(x>>1))&(mask>>1)).bit_count()
    count=[x.bit_count() for x in range(mask+1)]
    f=[flips(x) for x in range(mask+1)]
    totals=defaultdict(Q);powers=defaultdict(Q)
    for b in range(mask+1):
        orb=[((b<<j)&mask)|(b>>(n-j)) for j in range(n)]
        for mode in ['fixed','scan']:
            hist=defaultdict(Counter);joint=defaultdict(Counter);pairs=defaultdict(Counter)
            for x in range(mask+1):
                s=n-(count[x^b] if mode=='fixed' else min(count[x^v] for v in orb))
                pairs[count[x],f[x],s][count[x^b]]+=1
                hist[count[x]][s]+=1
                joint[count[x],f[x]][s]+=1
            for k,h in hist.items():
                rule=boundary(h)
                if mode=='fixed':
                    a=[(1,)]*k+[(0,)]*(n-k);y=[(1,)]*count[b]+[(0,)]*(n-count[b])
                    ref=full(a,y)
                    assert all(ref[i]*comb(n,k)==h[i]*sum(ref) for i in range(n+1))
                for j in range(n):
                    h2=joint.get((k,j))
                    if not h2:continue
                    corrected=boundary(h2)
                    for s,num in h2.items():
                        for name,p in [('uniform',rule[s]),('condition_flips',corrected[s])]:
                            totals[mode,name,j+f[b]]+=num*p
                            if p and mode=='scan' and name=='condition_flips':
                                for distance,mult in pairs[k,j,s].items():powers[f[b],distance]+=mult*p
                        # Ordinary inclusive permutation p without randomized ties
                        if 20*sum(c for v,c in h.items() if v>=s)<=sum(h.values()):
                            totals[mode,'inclusive',j+f[b]]+=num
    rows=[]
    for stay in [Q(1,10),Q(1,4),Q(1,2),Q(3,4),Q(9,10),Q(19,20)]:
        row={'n':n,'stay':float(stay)}
        for mode in ['fixed','scan']:
            for method in ['uniform','condition_flips','inclusive']:
                prob=sum(totals[mode,method,j]*(1-stay)**j*stay**(2*n-2-j)/4 for j in range(2*n-1))
                if method=='condition_flips' or (method=='uniform' and stay==Q(1,2)):assert prob==Q(1,20)
                row[mode+'_'+method]=str(prob)
        # Alternative: draw B as before, then copy B into X with independent bit flips.
        for noise in [Q(0),Q(1,10),Q(1,4)]:
            power=sum(v*(1-stay)**j*stay**(n-1-j)*noise**d*(1-noise)**(n-d)/2 for (j,d),v in powers.items())
            row['corrected_copy_noise_'+str(float(noise))]=str(power)
        rows.append(row)
    return rows
if __name__=='__main__':print(json.dumps(run(7)+run(10),indent=2))
