"""The CLINC150 run. S2 and S3 failed, so the rules leave only S1 to repeat here: random replay against no sleep. python confirm.py -> raw/clinc-*.npz, results-clinc.json"""
import os
from replay import *
best={(r['arm'],r['stream'],r['budget']):r['best'] for r in map(json.loads,open('tuning/part1.jsonl')) if r['model']}; S=Set('clinc'); n=len(S.y); os.makedirs('raw',exist_ok=True); Z={}
for stream in ('shift','mixed'):
    for b in (1,5):
        out={}
        for arm in ('none','random'):
            p=best.get((arm,stream,float(b))) or best[(arm,stream,1.)]; h=np.full((40,n),-1,np.int8); on=np.zeros(40)
            for k in range(40): x=play(S,arm,9000+k,stream,p,b); on[k]=x[0]; h[k,x[3][2]]=x[3][3]
            out[arm]=h; out[arm+'|online']=on
        Z[stream,b]=out; np.savez_compressed(f'raw/clinc-{stream}-{b}.npz',**out)
g=np.random.default_rng(0); w=g.multinomial(n,np.ones(n)/n,size=10000); m=np.zeros(10000); e=[]
for c in Z:
    x,y=[np.where(Z[c][a]<0,np.nan,Z[c][a].astype(float)) for a in ('random','none')]; d=x-y; s,k=np.nansum(d,0),(~np.isnan(d)).sum(0); m+=100*(w@s)/(w@k)/4; e.append(100*s.sum()/k.sum())
R={'share right, held out':{a:{f'{c[0]}-{c[1]}':round(100*float(Z[c][a][Z[c][a]>=0].mean()),1) for c in Z} for a in ('none','random')},'S1 random - none':[round(float(np.mean(e)),2)]+[round(float(v),2) for v in np.percentile(m,[2.5,97.5])]}
json.dump(R,open('results-clinc.json','w'),indent=1); print(json.dumps(R))
