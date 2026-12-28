import json,glob,sys,re
import numpy as np
B=sys.argv[1]; NB=int(sys.argv[2]) if len(sys.argv)>2 else 1000
G='gpt-4o-2024-05-13'; C='claude-3-5-sonnet-20240620'
pat=re.compile(r"\[\[([AB<>=]+)\]\]")
V={'A>>B':2,'A>B':1,'A=B':0,'B>A':-1,'B>>A':-2,'A<B':-1,'A<<B':-2,'B<A':1,'B<<A':2,'B=A':0}
def val(j):
    if not j or not j.get('decision'): return 0
    m=[x for x in pat.findall(j['judgment']['response']) if x]
    return V.get(m[-1],0) if m else 0
def dom(s): return 0 if s.startswith('mmlu') else {'livebench-math':1,'livebench-reasoning':2,'livecodebench':3}[s]
def load(resp):
    out={}
    for f in sorted(glob.glob(f'{B}/outputs/*response_model={resp},judge_name=arena_hard,*')):
        m=f.split('judge_model=')[1][:-6]; R=[json.loads(l) for l in open(f)]
        t=np.array([val(r['judgments'][0])-val(r['judgments'][1]) for r in R]); y=np.array([1 if r['label']=='A>B' else -1 for r in R])
        out[m]=dict(mag=abs(t),cor=(np.sign(t)*y+1)/2,d=np.array([dom(r['source']) for r in R]),g=np.unique([r['question'] for r in R],return_inverse=True)[1],pid=[r['pair_id'] for r in R])
    return out
def top(score,cor):
    k=len(cor)/2; r=0; left=k
    for s in np.unique(score)[::-1]:
        c=cor[score==s]; u=min(left,len(c)); r+=u*c.mean(); left-=u
        if left<=0: break
    return r/k
def ridge(X,y):
    w=np.zeros(X.shape[1]); P=np.eye(X.shape[1]); P[0,0]=1e-6
    for _ in range(12):
        p=1/(1+np.exp(-X@w)); w-=np.linalg.solve((X.T*(p*(1-p)))@X+P, X.T@(p-y)+P@w)
    return w
def feat(m,d): return np.column_stack([np.ones(len(m)),m/4,*[(d==k)*1. for k in range(4)]])
def one(D,n,rng,idx):
    # idx: item indices (bootstrap keeps groups whole); split by original question
    g=D['g'][idx]; u=np.unique(g); rng.shuffle(u); order={x:i for i,x in enumerate(u)}
    rank=np.array([order[x] for x in g]); o=np.argsort(rank,kind='stable'); cut=n
    while cut<len(o) and rank[o[cut]]==rank[o[cut-1]]: cut+=1
    tr,te=idx[o[:cut]],idx[o[cut:]]
    m,c,d=D['mag'],D['cor'],D['d']; base=c[tr].mean()
    rate=np.array([(c[tr][d[tr]==k].sum()+4*base)/((d[tr]==k).sum()+4) for k in range(4)])
    w=ridge(feat(m[tr],d[tr]),c[tr])
    return [c[te].mean(),top(m[te],c[te]),top(rate[d[te]],c[te]),top(np.round(feat(m[te],d[te])@w,9),c[te])]
def run(S,n,reps,rng,boot=False):
    first=next(iter(S.values())); groups={}
    for i,x in enumerate(first['g']): groups.setdefault(x,[]).append(i)
    keys=list(groups); idx=np.arange(len(first['g']))
    if boot: idx=np.concatenate([groups[keys[k]] for k in rng.integers(0,len(keys),len(keys))])
    return np.array([[one(D,n,rng,idx) for _ in range(reps)] for D in S.values()]).mean(1)
ci=lambda a:[round(float(x)*100,1) for x in np.percentile(a,[2.5,97.5])]
res={}; sets={'main':load(G),'second':load(C)}
for name,S in sets.items():
    f=next(iter(S.values())); assert all(D['pid']==f['pid'] for D in S.values())
    res[name]={'models':{m:{'overall':round(100*D['cor'].mean(),1),'by_domain':[round(100*D['cor'][D['d']==k].mean(),1) for k in range(4)],'by_size':{int(z):[round(100*D['cor'][D['mag']==z].mean(),1),int((D['mag']==z).sum())] for z in range(5) if (D['mag']==z).any()}} for m,D in S.items()}}
    for n in ([10,25,50,100,150] if name=='main' else [50]):
        rng=np.random.default_rng(1); p=run(S,n,200,rng); q=p.mean(0)
        r={'random,own,domain,both':[round(100*x,1) for x in q],'per_model':{m:[round(100*x,1) for x in v] for m,v in zip(S,p)}}
        if n==50:
            b=np.array([run(S,n,20,rng,True).mean(0) for _ in range(NB)])
            for lab,i,j in [('both-own',3,1),('own-random',1,0),('domain-own',2,1),('domain-random',2,0),('both-domain',3,2)]:
                r[lab]=[round(100*(q[i]-q[j]),1),ci(b[:,i]-b[:,j])]
        res[name][n]=r
A=lambda s,m:sets[s][m]
def by(D): 
    o={}
    for x,c in zip(D['g'],D['cor']): o.setdefault(x,[]).append(c)
    return [np.array(v) for v in o.values()]
def inter(f): return ((f('main',G)-f('main',C))+(f('second',C)-f('second',G)))/2
pt=inter(lambda s,m:A(s,m)['cor'].mean()); rng=np.random.default_rng(2); bs=[]
BY={(s,m):by(A(s,m)) for s in sets for m in (G,C)}
for _ in range(5000):
    k={s:rng.integers(0,len(BY[s,G]),len(BY[s,G])) for s in sets}
    bs.append(inter(lambda s,m:np.concatenate([BY[s,m][i] for i in k[s]]).mean()))
res['P3']={'cells':{f'{m} on {s}':round(100*A(s,m)['cor'].mean(),1) for s in sets for m in (G,C)},'own-minus-other':[round(100*pt,1),ci(np.array(bs))]}
json.dump(res,open('results.json','w'),indent=1); print(json.dumps(res,indent=1))
