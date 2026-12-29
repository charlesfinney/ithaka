import json,glob,numpy as np
S=0; B=10000; R={}; ids=None
for f in sorted(glob.glob('raw/part-*.json')):
    for x in json.load(open(f)): R.setdefault(x['k']['name'],[]).append((x['k']['order'],[(a[0],a[1],a[3]) for a in x['log']]))
N=400; orders=[9300+o for o in range(4)]; seq={o:np.random.default_rng(o).permutation(N) for o in orders}
def grid(name):
    """order x question, blank for the first 100 of each order"""
    G=np.full((4,N),np.nan); runs=dict(R[name])
    for k,o in enumerate(orders):
        r=runs.get(o) or runs[9300]; y={a:b for a,b,_ in r}
        for i in seq[o][100:]: G[k,i]=y[i]
    return G
G={n:grid(n) for n in R}; pct=lambda x: round(100*float(x),1)
def quarters(n):
    out=[]
    for k,o in enumerate(orders):
        r=dict(R[n]).get(o) or dict(R[n])[9300]; y={a:b for a,b,_ in r}; out.append([np.mean([y[i] for i in q]) for q in np.array_split(seq[o],4)])
    return [pct(v) for v in np.mean(out,0)]
def diff(a,b):
    d=G[a]-G[b]; s=np.nansum(d,0); c=(~np.isnan(d)).sum(0); rng=np.random.default_rng(S); w=rng.integers(0,N,(B,N)); m=s[w].sum(1)/c[w].sum(1); lo,hi=np.quantile(m,[.005,.995])
    return dict(points=pct(s.sum()/c.sum()),low=pct(lo),high=pct(hi),orders=[pct(v) for v in np.nanmean(d,1)],passed=bool(lo>0))
Z='dopamine_sleep'; marks={'W1 it learns to write':(Z,'untouched'),'W2 sleep helps':(Z,'dopamine_awake'),'W3 surprise beats plain reward':(Z,'reward_sleep'),'W4 beats the rival, same feedback':(Z,'examples'),'W5 beats the rival, same feedback and advice':(Z+'_advice','examples_advice')}
out={'right':{n:dict(after100=pct(np.nanmean(G[n])),orders=[pct(v) for v in np.nanmean(G[n],1)],quarters=quarters(n),written=round(float(np.mean([a[2] for _,r in R[n] for a in r])),1)) for n in R},'marks':{m:diff(a,b) for m,(a,b) in marks.items()},'also':{f'{a} minus {b}':diff(a,b) for a,b in (('dopamine_awake','untouched'),('reward_sleep','untouched'),('examples','untouched'),('untouched_advice','untouched'),(Z,'untouched_advice'),(Z+'_advice','untouched_advice'),(Z,'examples_advice')) if a in R and b in R}}
json.dump(out,open('results.json','w'),indent=1); print(json.dumps(out['right']).replace('}, ','},\n')); print(json.dumps({**out['marks'],**out['also']}).replace('}, ','},\n'))
