"""Broken-tool world on the model's answer table. Five tools do the same job; exactly one is good at a time; it changes without notice.
All arms: same frozen model, same log of the last 4 calls, same breaks, same luck. They differ only in the temperature rule."""
import numpy as np
K,W,BAD=4,4,.05; REL=np.array([.95,.8,.65])
class World:
    def __init__(s,n,steps,seed):
        r=np.random.default_rng(seed); s.n,s.steps=n,steps; s.rel=np.arange(n)%3; s.p=REL[s.rel]; s.good=np.zeros((n,steps),int); s.since=np.zeros((n,steps),int); s.breaks=np.zeros((n,steps),int)
        for i in range(n):
            t=0; g=int(r.integers(K)); b=0
            while t<steps: m=int(r.integers(25,46)); s.good[i,t:t+m]=g; e=min(m,steps-t); s.since[i,t:t+e]=np.arange(e); s.breaks[i,t:t+e]=b; t+=m; b+=1; g=int((g+r.integers(1,K))%K)
        s.u=r.random((n,steps)); s.v=r.random((n,steps)); s.after=(s.breaks>0)&(s.since<20); s.r2=r.random((n,steps,K))
def logp(x): x=x-x.max(1,keepdims=True); return x-np.log(np.exp(x).sum(1,keepdims=True))
def entropy(x): l=logp(x); return -(np.exp(l)*l).sum(1)
def run(X,w,rule):
    """X: table [length, code, tool]. rule: dict with kind and settings. Returns success, tool, temperature, signal: each [stream, step]"""
    n=w.n; I=np.arange(n); code=np.zeros(n,int); f=np.full(n,.5); u=np.full(n,.5); last=np.full(n,-1); row=np.zeros(n,int); R,A,TT,S=[np.zeros((n,w.steps)) for _ in range(4)]; k=rule['kind']; a_=np.ones((n,K)); b_=np.ones((n,K)); N=np.zeros(n); e=np.zeros(n); dry=np.zeros(n); home=np.full(n,-1); br=np.zeros(n); LA=np.full((n,W),-1); LR=np.zeros((n,W),int); Q=[np.zeros((n,w.steps)) for _ in range(5)]
    for t in range(w.steps):
        x=X[min(t,W)][code].astype(float); T0=rule.get('T0',1.); sig=np.zeros(n)
        if k=='surprise': sig=np.maximum(0,u-f); T=T0*np.exp(rule['k']*sig)
        elif k=='full':
            # error: recent failure rate; stall: calls since the last success; strange: share of the last 4 calls that were not a success of the tool that worked most recently
            odd=((LA>=0)&~((LR==1)&(LA==home[:,None]))).mean(1); x3=rule['a']*e+rule['b']*np.minimum(1,dry/rule['m'])+rule['c']*odd; goal=np.maximum(0,x3-rule['th'])/(1-rule['th']); N=N+np.where(goal>N,rule['up'],rule['down'])*(goal-N)
            br=br+rule['rho']*(N-br); sig=N; T=T0*np.exp(rule['k']*N*(1-rule['beta']*br))
            for q_,v in zip(Q,(e,np.minimum(1,dry/rule['m']),odd,N,br)): q_[:,t]=v
        elif k=='decline': sig=1-f; T=T0*np.exp(rule['k']*sig)
        elif k=='entropy': sig=entropy(x); T=np.maximum(1e-3,T0*.8**np.minimum(200,rule['th']/np.maximum(sig,1e-9)))
        elif k=='given': T=rule['T'][:,t]
        elif k=='known': T=np.where((w.breaks[:,t]>0)&(rule['found']<w.breaks[:,t]),rule['hot'],T0)
        else: T=np.full(n,T0)
        z=x/T[:,None]
        if k=='guard': m=row>=rule['n']; z[I[m],last[m]]=-1e9
        pr=np.exp(logp(z)); c=pr.cumsum(1); a=np.minimum((c<=(w.v[:,t]*c[:,-1])[:,None]).sum(1),K-1)
        if k=='thompson': z=np.random.default_rng([7,t]).beta(a_,b_)
        if k=='stay': z=w.r2[:,t].copy(); q=last>=0; z[I[q],last[q]]=np.where(row[q]>=rule['n'],-1,9)
        if k in('thompson','stay'): a=z.argmax(1)
        r=(w.u[:,t]<np.where(a==w.good[:,t],w.p,BAD)).astype(int)
        if k=='known': rule['found']=np.where((a==w.good[:,t])&(r==1),w.breaks[:,t],rule['found'])
        if k=='thompson': a_=1+(a_-1)*rule['d']; b_=1+(b_-1)*rule['d']; a_[I,a]+=r; b_[I,a]+=1-r
        e+=rule.get('fast',.3)*((1-r)-e); dry=np.where(r==1,0,dry+1); home=np.where(r==1,a,home); LA=np.c_[LA[:,1:],a]; LR=np.c_[LR[:,1:],r]
        row=np.where(r==1,0,np.where(a==last,row+1,1)); last=a; f+=rule.get('fast',.3)*(r-f); u+=rule.get('slow',.05)*(r-u)
        code=(code*2*K+a*2+r)%(2*K)**W; R[:,t],A[:,t],TT[:,t],S[:,t]=r,a,T,sig
    if k=='full': rule['parts']=Q
    return R,A,TT,S
