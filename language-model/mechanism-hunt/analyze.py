"""python analyze.py A B patients|bank -> gain of A over B, 95% paired bootstrap over cases (per-case mean across orders, cases after position 100)"""
import sys, numpy as np
def percase(f):
    z=np.load(f); O,S=z['order'],z['right']; n=O.shape[1]; tot=np.zeros(n); cnt=np.zeros(n)
    for o,s in zip(O,S): tot[o[100:]]+=s[100:]; cnt[o[100:]]+=1
    return tot/np.maximum(cnt,1), cnt>0
a,b,t=sys.argv[1:4]; A,ma=percase(f'raw/{a}-{t}.npz'); B,mb=percase(f'raw/{b}-{t}.npz'); m=ma&mb; d=(A-B)[m]; g=np.random.default_rng(0)
bs=[d[g.integers(0,len(d),len(d))].mean() for _ in range(2000)]
print(f'{t}: {a} minus {b}: {100*d.mean():+.1f} points [{100*np.percentile(bs,2.5):+.1f}, {100*np.percentile(bs,97.5):+.1f}]  ({a} {100*A[m].mean():.1f}%, {b} {100*B[m].mean():.1f}%)')
