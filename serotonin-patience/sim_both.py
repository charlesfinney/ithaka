"""Queue of coding jobs, limited tokens, real recorded tries. All policies share the same estimate p of 'the next try passes';
only patience differs. Patience gamma = exp(-rho): keep trying while p > 1 - gamma**c."""
import json,numpy as np
from numba import njit
F=8 # features: bias, log(1+n), last kind assertion, share of repeated answers, best partial tests, first-try likelihood per token, log tokens, n>=1
def load(path):
    d=[json.loads(l) for l in open(path)]; d=[r for r in d if len(r['kind'])==24]
    P=np.array([[k=='pass' for k in r['kind']] for r in d],dtype=np.int8); T=np.array([r['tok'] for r in d],dtype=np.float64); R=np.array([r['read'] for r in d],dtype=np.float64)
    A=np.array([[k=='AssertionError' for k in r['kind']] for r in d],dtype=np.float64); S=np.array([r['score'] for r in d])/T; Q=np.array([r['part'] for r in d],dtype=np.float64)/3
    return dict(P=P,T=T,R=R,A=A,S=S,Q=Q,ids=[r['id'] for r in d])
@njit(cache=True)
def feat(n,a,s,q,t,o):
    o[0]=1; o[1]=np.log(1+n); o[2]=a; o[3]=s; o[4]=q; o[5]=np.log(t/80); return
@njit(cache=True)
def life(P,T,R,A,S,Q,hard,easy,ph,ex,sig,cut,B,W,pol,a,b,w,m,yoke,seed,trace):
    """One working life of B tokens in one workplace. ph, ex: share of hard jobs and opening tokens before and after `cut` tokens.
    pol 0 tries<a | 1 constant patience rho=a | 2 SIGNAL: rho=leaky (m solved at rate a + solved)/(tokens), leak b per 1000 tokens, weight w
    3 stop when the job cost more than a * recent tokens per solved job (same average as 2, m=1) | 4 yoked: rho read from another life | 5 opening rule tokens<a*open+b
    6 bandit over numbers of tries, exploration a
    7 SIGNAL WITH FORESIGHT: rho = a * (solved per job)/(opening cost + try tokens per job), leaky averages (b per job), prior worth m jobs
    8 opening rule on the running average opening cost, leak w"""
    np.random.seed(seed); used=0.0; solved=0; jobs=0; K=P.shape[1]; o=np.zeros(6)
    arms=np.array([1,2,3,4,6,9,14,24]); ar=np.zeros(8); at=np.zeros(8); an=np.zeros(8); arm=0
    r0=a if pol==2 else 1/1000.
    sr=m; st=m/r0; jn=0.0; jq=0.0; jt=0.0; jo=0.0
    while used<B:
        f=0 if used<cut else 1
        j=hard[np.random.randint(len(hard))] if np.random.random()<ph[f] else easy[np.random.randint(len(easy))]
        perm=np.random.permutation(K); x0=ex[f]*np.exp(sig*np.random.randn()-sig*sig/2); c=R[j]+x0; used+=c; pend=c; spent=c; tok=0.0; ass=0.0; sc=0.0; q=0.0; ok=0; n=0; t0=used
        if pol==6:
            N=an.sum(); best=-1.0
            for x in range(8):
                v=1e9-x*0 if an[x]==0 else (ar[x]/at[x])/(solved/max(used,1.)+1e-9)*0.5+a*np.sqrt(np.log(N+1)/an[x])
                if v>best: best=v; arm=x
        if pol==7: jn=jn*(1-b)+1; jo=jo*(1-b)+c
        if pol==8: jn=jn*(1-w)+1; jo=jo*(1-w)+c
        while True:
            i=perm[n]; t=T[j,i]; used+=t; pend+=t; spent+=t; tok+=t; n+=1; ass+=A[j,i]; sc+=S[j,i]; q=max(q,Q[j,i])
            if used>B: break
            if P[j,i]: ok=1; solved+=1
            l=(1-b)**(pend/1000.) if pol==2 or pol==3 else 1.0; sr=sr*l+ok; st=st*l+pend; pend=0.0
            if ok or n>=K: break
            rho=max(sr/st,1e-7)
            feat(n,ass/n,sc/n,q,tok/n,o); z=0.0
            for g in range(6): z+=W[g]*o[g]
            p=1/(1+np.exp(-z)); ch=tok/n
            if pol==0: go=n<a
            elif pol==1: go=p>1-np.exp(-a*ch)
            elif pol==2: go=p>1-np.exp(-a*(rho/a)**w*ch)
            elif pol==3: go=spent<a/rho
            elif pol==4: go=p>1-np.exp(-yoke[min(int(used/1000.),len(yoke)-1)]*ch)
            elif pol==5: go=tok<a*(c-R[j])+b
            elif pol==6: go=n<arms[arm]
            elif pol==7: go=p>1-np.exp(-a*(m*.45+jq)/(m+jn)/(jo/jn+(m*150+jt)/(m+jn))*ch)
            else: go=tok<a*jo/jn+b
            if not go: break
        jobs+=1
        if pol>=7: jq=jq*(1-b)+ok; jt=jt*(1-b)+tok
        if pol==6: an[arm]+=1; ar[arm]+=ok; at[arm]+=spent
        if len(trace)>1:
            for x in range(int(t0/1000.),min(int(used/1000.)+1,len(trace))): trace[x]=a*(max(sr/st,1e-7)/a)**w if pol==2 else (a*(m*.45+jq)/(m+jn)/(jo/jn+(m*150+jt)/(m+jn)) if pol==7 else 0.0)
    return solved
def fit(D,seed=0,reps=60):
    """logistic: chance that the next try passes, given what the failed tries looked like"""
    r=np.random.default_rng(seed); X=[];Y=[];o=np.zeros(6)
    for _ in range(reps):
        for j in range(len(D['P'])):
            p=r.permutation(24); q=0;a=0;s=0;t=0
            for n,i in enumerate(p[:-1]):
                if D['P'][j,i]: break
                a+=D['A'][j,i]; s+=D['S'][j,i]; t+=D['T'][j,i]; q=max(q,D['Q'][j,i]); feat(n+1,a/(n+1),s/(n+1),q,t/(n+1),o); X.append(o.copy()); Y.append(D['P'][j,p[n+1]])
    X=np.array(X);Y=np.array(Y,float); w=np.zeros(6)
    for _ in range(30):
        m=1/(1+np.exp(-X@w)); H=(X*(m*(1-m))[:,None]).T@X+np.eye(6); w+=np.linalg.solve(H,X.T@(Y-m)-w)
    return w,X,Y
