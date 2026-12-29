"""python analyze.py -> results.json. Uses only raw/ and the pass marks in RULES.md."""
import numpy as np, json, glob
rng=np.random.default_rng(0); D={a:(np.load(f'raw/{a}.npz')['right'],np.load(f'raw/{a}.npz')['order']) for a in ('rival','frozen')}
for a in ('dopamine_awake','average_awake','dopamine_sleep','average_sleep','reward_sleep'):
    L=np.stack([np.load(f)['log'] for f in sorted(glob.glob(f'raw/{a}-*.npz'))]); D[a]=(L[:,:,2].astype(int),L[:,:,0].astype(int))
def per(a):
    R,O=D[a]; n=R.shape[1]; s=np.zeros(n); k=np.zeros(n)
    for r,o in zip(R,O): s[o[100:]]+=r[100:]; k[o[100:]]+=1
    return s,k
def diff(a,b):
    (s,k),(t,l)=per(a),per(b); n=len(s); I=rng.integers(0,n,(10000,n)); x=s[I].sum(1)/k[I].sum(1)-t[I].sum(1)/l[I].sum(1); q=np.percentile(x,[.5,99.5])*100; m=lambda a:D[a][0][:4,100:].mean(1); o=(m(a)-m(b))*100
    return dict(points=round(float(s.sum()/k.sum()-t.sum()/l.sum())*100,1),low=round(float(q[0]),1),high=round(float(q[1]),1),orders=[round(float(v),1) for v in o],passed=bool(q[0]>0))
out=dict(right={a:dict(after100=round(float(R[:,100:].mean())*100,1),orders=[round(float(x)*100,1) for x in R[:4,100:].mean(1)],quarters=[round(float(x.mean())*100,1) for x in np.array_split(R,4,1)]) for a,(R,O) in D.items()},rules={})
for n,T in dict(N1=['dopamine_awake'],N2=['reward_sleep','average_sleep'],N3=['average_awake'],N4=['rival']).items():
    c={b:diff('dopamine_sleep',b) for b in T}; out['rules'][n]=dict(passed=all(v['passed'] for v in c.values()),dopamine_sleep_minus=c)
out['also']=dict(dopamine_awake_minus_average_awake=diff('dopamine_awake','average_awake'),dopamine_awake_minus_frozen=diff('dopamine_awake','frozen'))
json.dump(out,open('results.json','w'),indent=1); print(json.dumps(out,indent=1))
