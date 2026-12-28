import json,sys,numpy as np
H=[json.loads(l) for l in open(sys.argv[1])]; A=list(H[0]['a']); print(len(H),'cases, scored after the first 100')
c={a:np.array([h['a'][a][0]==h['y'] for h in H],float) for a in A}; rng=np.random.default_rng(0); n=len(H)-100; ix=rng.integers(0,n,(10000,n))
R={'accuracy':{a:round(100*c[a][100:].mean(),1) for a in A},'by_quarter_after_100':{a:[round(100*x.mean(),1) for x in np.array_split(c[a][100:],4)] for a in A}}
def d(a,b): x=(c[a]-c[b])[100:]; return [round(100*x.mean(),1),[round(float(v),1) for v in np.percentile(100*x[ix].mean(1),[2.5,97.5])]]
for nm,a,b in (('V instant-none','instant','none'),('L1 loop-wait','loop:0','wait'),('L2 loop-self','loop:0','self:0'),('T self-wait','self:0','wait'),('wait-none','wait','none'),('self-none','self:0','none'),('random-none','random','none'),('instant-loop','instant','loop:0')): R[nm]=d(a,b)
json.dump(R,open(sys.argv[2],'w'),indent=1); print(json.dumps(R,indent=1))
