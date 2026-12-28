"""Paired bootstrap over messages. python analyze.py SET  -> results-SET.json"""
from replay import *
which=sys.argv[1]; C=[(s,b) for s in ('shift','mixed') for b in (1,5)]; Z={c:np.load(f'raw/{which}-{c[0]}-{c[1]}.npz') for c in C}; g=np.random.default_rng(0)
def per(arm,c):
    a=arm if arm in Z[c] else None
    h=Z[c][a].astype(float); h[h<0]=np.nan; return h
def cmp(a,b,cells=C,level=95):
    D=[]
    for c in cells: x,y=per(a,c),per(b,c); k=min(len(x),len(y)); d=x[:k]-y[:k]; D.append((np.nansum(d,0),(~np.isnan(d)).sum(0)))
    n=D[0][0].size; m=np.zeros(10000); w=g.multinomial(n,np.ones(n)/n,size=10000) if n<=6000 else None
    for s,k in D: m+=100*(w@s)/(w@k)/len(D)
    e=np.mean([100*s.sum()/k.sum() for s,k in D]); q=(100-level)/2; return [round(float(e),2)]+[round(float(v),2) for v in np.percentile(m,[q,100-q])]
R={'share right, held out':{a:{f'{c[0]}-{c[1]}':round(100*float(np.nanmean(per(a,c))),1) for c in C if a in Z[c]} for a in Z[C[0]].files if '|' not in a},'share right while learning':{a[:-7]:{f'{c[0]}-{c[1]}':round(100*float(Z[c][a].mean()),1) for c in C if a in Z[c]} for a in Z[C[0]].files if '|' in a}}
# with no sleep, budget does not matter: use the budget 1 run in both cells
W='recent surprise surprise_max wins failures balanced stale gain_need half_recent dream downscale'.split()
R['S1 random - none']=cmp('random','none'); R['S2 surprise - random']=cmp('surprise','random'); R['S3 each - random, 99.5%']={a:cmp(a,'random',level=99.5) for a in W}; R['random_plus20 - random']=cmp('random_plus20','random'); R['awake - random']=cmp('awake','random')
R['validity: model - word counts, budget 5']=cmp('random','random-nomodel',[c for c in C if c[1]==5]); L=[c for c in C if 'linucb' in Z[c]]; R['linucb - random, budget 1']=cmp('linucb','random',L)
json.dump(R,open(f'results-{which}.json','w'),indent=1); print(json.dumps(R,indent=1))
