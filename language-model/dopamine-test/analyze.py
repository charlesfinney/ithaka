"""python analyze.py -> results.json and a table. Uses only raw/ and the rules in RULES.md."""
import numpy as np, json, glob
C0=100; rng=np.random.default_rng(0)
def percase(right,order):
    n=right.shape[1]; s=np.zeros(n); k=np.zeros(n)
    for r,o in zip(right,order): s[o[C0:]]+=r[C0:]; k[o[C0:]]+=1
    return s,k
D={}
for f in glob.glob('raw/*.npz'):
    z=np.load(f); a=f[4:-4]
    if a.startswith('A-'): continue
    a,w=a.rsplit('-',1); D[('B',w,a)]=(z['right'],z['order'])
A={}
for f in sorted(glob.glob('raw/A-*.npz')): z=np.load(f)['log']; A.setdefault(f[6:].rsplit('-',1)[0],[]).append(z)
for a,v in A.items(): D[('A','patients',a)]=(np.stack([z[:,2] for z in v]).astype(int),np.stack([z[:,0] for z in v]).astype(int))
if A:
    v=next(iter(A.values())); z=np.load('raw/frozen-patients.npz'); top={}
    for r,o in zip(z['right'],z['order']): top.update(zip(o.tolist(),r.tolist()))
    o=np.stack([x[:,0] for x in v]).astype(int); D[('A','patients','frozen')]=(np.array([[top[i] for i in q] for q in o]),o)
def diff(k,a,b):
    (sa,na),(sb,nb)=percase(*D[(*k,a)]),percase(*D[(*k,b)]); n=len(sa); I=rng.integers(0,n,(10000,n)); f=lambda s,c:s[I].sum(1)/c[I].sum(1); x=f(sa,na)-f(sb,nb); q=np.percentile(x,[.5,99.5])*100
    p=lambda k,a:D[(*k,a)][0][:,C0:].mean(1); o=(p(k,a)-p(k,b))*100; return dict(points=round(float(sa.sum()/na.sum()-sb.sum()/nb.sum())*100,1),low=round(float(q[0]),1),high=round(float(q[1]),1),order_sd=round(float(o.std(ddof=1)),1),orders_ahead=f'{int((o>0).sum())}/{len(o)}',passed=bool(q[0]>0))
B=[('B','patients'),('B','bank')]
R=dict(D1=[(k,'dopamine','frozen') for k in B],D2=[(k,'dopamine',x) for k in B for x in ('reward','average')],D3=[(k,'dopamine','shuffled') for k in B],S1=[(k,'sleep','dopamine') for k in B],S2=[(k,'sleep','bandit') for k in B],S3=[(k,'sleep',x) for k in B for x in ('reward_sleep','average_sleep')],M1=[(k,'sleep','sleep_no_model') for k in B],A1=[(('A','patients'),'dopamine','frozen')],A2=[(('A','patients'),'dopamine',x) for x in ('reward','average')])
out=dict(right={},rules={})
for k in sorted(D): r=D[k][0]; out['right']['/'.join(k)]=dict(after100=round(r[:,C0:].mean()*100,1),order_sd=round(float(r[:,C0:].mean(1).std(ddof=1))*100,1),quarters=[round(x.mean()*100,1) for x in np.array_split(r,4,1)])
for n,T in R.items():
    c={f'{k[0]} {k[1]}: {a} - {b}':diff(k,a,b) for k,a,b in T if (*k,a) in D and (*k,b) in D}; out['rules'][n]=dict(passed=len(c)==len(T) and all(v['passed'] for v in c.values()),complete=len(c)==len(T),comparisons=c)
json.dump(out,open('results.json','w'),indent=1)
for k,v in out['right'].items(): print(f"{k:32}{v['after100']:6} sd {v['order_sd']:4}  {v['quarters']}")
for n,v in out['rules'].items():
    print(n,'PASSED' if v['passed'] else 'FAILED' if v['complete'] else 'INCOMPLETE')
    for a,c in v['comparisons'].items(): print('   ',a,c['points'],[c['low'],c['high']],'orders',c['orders_ahead'],'sd',c['order_sd'])
