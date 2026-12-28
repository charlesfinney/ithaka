# Added AFTER the scored run; exploratory, no pass mark. Which second look tells you whether the first was right?
import sys; sys.argv=[sys.argv[0],sys.argv[1],'0']
import json,glob,numpy as np,re,importlib.util
src=open('probe.py').read().split("ci=lambda")[0]; exec(src)
def games(resp):
    o={}
    for f in sorted(glob.glob(f'{B}/outputs/*response_model={resp},judge_name=arena_hard,*')):
        m=f.split('judge_model=')[1][:-6]; R=[json.loads(l) for l in open(f)]
        o[m]=(np.array([val(r['judgments'][0]) for r in R]),np.array([-val(r['judgments'][1]) for r in R]))
        y=np.array([1 if r['label']=='A>B' else -1 for r in R]); g=np.unique([r['question'] for r in R],return_inverse=True)[1]
    return o,y,g
def score(o,y,ix):
    acc={m:((np.sign(a[ix])*y[ix]+1)/2).mean() for m,(a,b) in o.items()}; rows=[]
    for m,(a,b) in o.items():
        a_,b_,y_=a[ix],b[ix],y[ix]; c=(np.sign(a_)*y_+1)/2; s=np.sign(a_)
        # a no-choice first look is never trusted first
        T=lambda z:top(np.where(s==0,-9,z),c)
        oth=[(k,v) for k,v in o.items() if k!=m]
        near=[v for k,v in oth if abs(acc[k]-acc[m])<=.06]; any_=[v for k,v in oth]
        r=[c.mean(),T(abs(a_)),T(s*np.sign(b_)),T(s*b_)]
        for grp in (near,any_): r.append(np.mean([T(s*v[1][ix]) for v in grp]) if grp else np.nan)
        rows.append(r)
    return np.array(rows)
for resp in (G,C):
    o,y,g=games(resp); ix=np.arange(len(y)); r=score(o,y,ix); q=np.nanmean(r,0)
    G_=[np.where(g==k)[0] for k in np.unique(g)]; rng=np.random.default_rng(3)
    b=np.array([np.nanmean(score(o,y,np.concatenate([G_[k] for k in rng.integers(0,len(G_),len(G_))])),0) for _ in range(500)])
    print(resp,len(o),'models'); 
    for i,l in enumerate(['first look, all verdicts','trust by stated strength of first look','trust by own second look, agree or not','trust by own second look, with strength','trust by a similar model\'s look','trust by any other model\'s look']):
        d=b[:,i]-b[:,1]; e=b[:,i]-b[:,3]
        print(f'{l:45s}{100*q[i]:6.1f}  minus stated strength {100*(q[i]-q[1]):5.1f} +-{196*d.std():4.1f}  minus own second look {100*(q[i]-q[3]):5.1f} +-{196*e.std():4.1f}')
