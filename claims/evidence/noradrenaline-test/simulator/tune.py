"""python tune.py OUT.json TABLE...   Tunes every rule on practice answers only. Goal: success per call, averaged over the practice tables.
Step 1: 600 streams, all candidates. Step 2: the best 15 of each kind on 3,000 other streams."""
import sys,json,itertools,numpy as np
from multiprocessing import Pool
from world import *
import os
XS=[np.load(p) for p in (sys.argv[2:] or ["T-practice1.npy","T-practice2.npy"])]; WS={}
def wd(n,s):
    if (n,s) not in WS: WS[n,s]=World(n,240,s)
    return WS[n,s]
H=25
def recover(R,w):
    ok=np.zeros(R.shape); ok[:,1:]=R[:,1:]*R[:,:-1]; tot=0;cnt=0
    for i in range(w.n):
        for q in range(1,w.breaks[i].max()+1):
            t=np.flatnonzero(w.breaks[i]==q)[:H]
            if len(t)<H: continue
            c=ok[i,t[1:]]; tot+=c.argmax()+2 if c.any() else H; cnt+=1
    return tot/cnt
def ev(a):
    c,n,s,full=a; w=wd(n,s); o=[]
    for X in XS:
        d=dict(c); 
        if d['kind']=='known': d['found']=np.zeros(n,int)
        R=run(X,w,d)[0]; o.append((100*R.mean(),recover(R,w) if full else 0))
    return c,[float(x) for x,_ in o],[float(y) for _,y in o]
r=np.random.default_rng(5); pick=lambda *v: float(r.choice(v))
def full(z=None):
    while True:
        v=np.array([pick(0,1,2),pick(0,1,2),pick(0,1,2)]); 
        if z=='only e': v=np.array([1,0,0.])
        elif z=='only s': v=np.array([0,1,0.])
        elif z=='only g': v=np.array([0,0,1.])
        elif z is not None: v[z]=0
        if v.sum(): break
    v=v/v.sum(); return dict(kind='full',T0=pick(.01,.1,.25,.5,.75,1),k=pick(1,2,3,4,6,8),a=float(v[0]),b=float(v[1]),c=float(v[2]),m=pick(2,3,4,6,8),th=pick(0,.1,.2,.3,.4,.5),up=pick(.3,.5,.7,1),down=pick(.05,.1,.2,.3,.5,.8),fast=pick(.2,.3,.4,.6),rho=pick(.02,.05,.1),beta=pick(0,.5,1))
G={'fixed':[dict(kind='fixed',T0=float(T)) for T in np.r_[.01,np.arange(.1,3.01,.1),3.5,4,5,6,8,12]],
 'full':[full() for _ in range(int(__import__("os").environ.get("NF",2500)))],'full, no error':[full(0) for _ in range(500)],'full, no stall':[full(1) for _ in range(500)],'full, no strangeness':[full(2) for _ in range(500)],
 'full, no brake':[dict(full(),beta=0.) for _ in range(500)],'full, error only':[full('only e') for _ in range(300)],'full, stall only':[full('only s') for _ in range(300)],'full, strangeness only':[full('only g') for _ in range(300)],
 'surprise':[dict(kind='surprise',T0=a,k=k,fast=f,slow=s) for a in (.01,.1,.25,.5,.75,1,1.5) for k in (1,2,3,4,6,8) for f in (.2,.4,.6) for s in (.02,.05,.1)],
 'decline':[dict(kind='decline',T0=a,k=k,fast=f) for a in (.01,.1,.25,.5,.75,1,1.5) for k in (.5,1,2,3,4,6,8) for f in (.1,.2,.4,.6)],
 'entropy':[dict(kind='entropy',T0=a,th=h) for a in (.5,.75,1,1.5,2,3,5,8) for h in (.01,.03,.1,.3,1,3,10)],
 'guard':[dict(kind='guard',T0=a,n=n) for a in (.01,.25,.5,.75,1,1.5,2) for n in (1,2,3,4)],
 'known':[dict(kind='known',T0=a,hot=h) for a in (.01,.25,.5,.75,1) for h in (1,2,4,8,30)],
 'win-stay lose-shift':[dict(kind='stay',n=1)],'stay':[dict(kind='stay',n=n) for n in (1,2,3,4)],'thompson':[dict(kind='thompson',d=d) for d in (.8,.85,.9,.95,.98)]}
if __name__=='__main__':
    out={}
    with Pool(int(__import__('os').environ.get('J','4'))) as P:
        print('always right',100*wd(3000,2).p.mean())
        for g,L in G.items():
            A=sorted(P.map(ev,[(c,600,1,False) for c in L],chunksize=4),key=lambda z:-np.mean(z[1]))[:15]; B=sorted(P.map(ev,[(c,3000,2,True) for c,_,_ in A]),key=lambda z:-np.mean(z[1])); c,x,y=B[0]; out[g]=c
            print(f'{g:24s} success {np.mean(x):.2f} {np.round(x,1)}  calls to recover {np.mean(y):.2f} {np.round(y,1)}  {c}',flush=True)
    json.dump(out,open(sys.argv[1],'w'),indent=1)
