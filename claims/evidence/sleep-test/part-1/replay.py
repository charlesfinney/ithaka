"""Sleep and replay on a frozen language model.
The model (cortex) reads a message; one plastic layer (one row of weights per answer) reads the model's state and picks 1 of K answers.
It learns only "right" or "wrong", through a dopamine error: row += rate * (reward - expected reward) * state.
Every DAY cases it sleeps: it relives stored (state, answer, reward) triples with the same rule. Every arm gets the same number of replays; only WHICH cases it relives differs."""
import numpy as np, numba as nb, re, sys, json
from collections import Counter
ARMS=['none','random','recent','surprise','surprise_max','wins','failures','balanced','stale','gain_need','half_recent','dream','downscale','random_plus20']
@nb.njit(cache=True)
def run(H,L,y,test,seed,arm,rate,prior,bonus,budget,day,alpha,mix,shrink):
    """H states, L model's own preference (cases x answers), y truth. test: held-out row numbers, never seen. Returns right/wrong per case, right/wrong on test, share of true-reward replays."""
    np.random.seed(seed); N,d=H.shape; K=L.shape[1]; W=np.zeros((K,d)); cnt=np.zeros(K); act=np.zeros(N,nb.int64); rew=np.zeros(N); pri=np.zeros(N); last=np.zeros(N); right=np.zeros(N,nb.int8); step=0.; wins=0.; reps=0
    for t in range(N):
        h=H[t]; q=W@h; s=q+prior*L[t]+bonus/np.sqrt(cnt+1)+1e-9*np.random.random(K); a=int(s.argmax()); r=1. if a==y[t] else 0.; dl=r-q[a]; W[a]+=rate*dl*h
        cnt[a]+=1; act[t]=a; rew[t]=r; right[t]=int(r); pri[t]=abs(dl); last[t]=step
        if (t+1)%day==0 and arm!=0:
            M=t+1; B=int(budget*day); B=int(B*1.2) if arm==13 else B; chunk=max(1,B//10); done=0; need=np.ones(M)
            if arm==9:
                m=np.zeros(d)
                for j in range(max(0,M-day),M): m+=H[j]
                m/=min(day,M)
                for j in range(M): need[j]=max(1e-3,H[j]@m)
            if arm==7:
                c=np.zeros(K)
                for j in range(M): c[act[j]]+=1
            if arm==12: W*=1-shrink
            while done<B:
                w=np.ones(M)
                if arm in (3,4): w=(pri[:M]+1e-3)**(alpha if arm==3 else 8.)
                elif arm==2: w[:max(0,M-day)]=0
                elif arm==5: w=np.where(rew[:M]>.5,1.,1.-mix)+1e-9
                elif arm==6: w=np.where(rew[:M]<.5,1.,1.-mix)+1e-9
                elif arm==7:
                    for j in range(M): w[j]=c[act[j]]**(-alpha)
                elif arm==8: w=(step-last[:M]+1.)**alpha
                elif arm==9: w=(pri[:M]+1e-3)**alpha*need
                elif arm==10: w[:max(0,M-day)]=(1-mix)/max(1,M-day); w[max(0,M-day):]=mix/min(day,M)
                cs=np.cumsum(w); n=min(chunk,B-done)
                for _ in range(n):
                    j=min(M-1,np.searchsorted(cs,np.random.random()*cs[-1])); a=act[j]; g=rew[j]; x=H[j]
                    if arm==11 and g>.5:   # dream: blend with another remembered win for the same answer
                        for _t in range(20):
                            u=np.random.randint(M)
                            if act[u]==a and rew[u]>.5: z=np.random.random()*mix; x=(1-z)*x+z*H[u]; x=x/np.sqrt(x@x)*np.sqrt(H[j]@H[j]); break
                    e=g-W[a]@x; W[a]+=rate*e*x; pri[j]=abs(e); step+=1; last[j]=step; wins+=g; reps+=1
                done+=n
    return right,W,wins/max(1,reps)
@nb.njit(cache=True)
def linucb(H,L,y,prior,bonus,ridge):
    N,d=H.shape; K=L.shape[1]; A=np.zeros((K,d,d)); B=np.zeros((K,d)); right=np.zeros(N,nb.int8)
    for k in range(K): A[k]=np.eye(d)/ridge
    s=np.zeros(K); TH=np.zeros((K,d))
    for t in range(N):
        h=H[t]
        for k in range(K): s[k]=prior*L[t,k]+TH[k]@h+bonus*np.sqrt(max(0.,h@(A[k]@h)))
        a=int(s.argmax()); r=1. if a==y[t] else 0.; right[t]=int(r); v=A[a]@h; A[a]-=np.outer(v,v)/(1+v@h); B[a]+=r*h; TH[a]=A[a]@B[a]
    return right,TH,0.
def unit(Z): return Z/np.maximum(1e-9,np.linalg.norm(Z,axis=1,keepdims=True))
def bags(fit,sets):
    w=lambda t:(lambda a:a+[x+' '+y for x,y in zip(a,a[1:])])(re.findall(r"[a-z']+",t.lower())); F=[w(t) for t in fit]; df=Counter(x for t in F for x in set(t)); v={x:i for i,x in enumerate(sorted(x for x in df if df[x]>1))}
    def bag(T):
        M=np.zeros((len(T),len(v)))
        for i,t in enumerate(T):
            for x,k in Counter(w(t)).items():
                if x in v: M[i,v[x]]=(1+np.log(k))*np.log(len(F)/df[x])
        return unit(M)
    return bag(fit),[bag(T) for T in sets]
class Set:
    """which = bank-practice | bank-scored | clinc. The compression to 256 numbers is fitted without labels: on the practice messages (bank) or on 500 messages set aside (clinc)."""
    def __init__(s,which,model=True,dim=256):
        z=np.load(f'/tmp/dop/{which}.npz'); y=z['y']; k=0
        if model: X,L=z['H'].astype(float),z['L'].astype(float); fit=np.load('/tmp/dop/bank-practice.npz')['H'].astype(float) if which!='clinc' else X[:500]
        else:
            f=np.load('/tmp/dop/bank-practice.npz')['text'] if which!='clinc' else z['text'][:500]; fit,(X,L)=bags(list(f),[list(z['text']),list(z['names'])])
        if which=='clinc': k=500
        mu=fit.mean(0)*model; V=np.linalg.svd(fit-mu,full_matrices=False)[2][:dim]; X,L=unit((X-mu)@V.T),unit((L-mu)@V.T); s.H=np.c_[X,np.ones(len(X))][k:]; s.L=(10*X@L.T)[k:]; s.y=y[k:].astype(np.int64); s.K=len(L)
    def split(s,seed,stream):
        """80% stream, 20% held out. shift: the kinds arrive in 7 groups, one after another; mixed: all together."""
        g=np.random.default_rng(seed); o=g.permutation(len(s.y)); n=len(o)//5; te,tr=o[:n],o[n:]
        if stream=='shift': grp=g.permutation(s.K)%7; tr=tr[np.argsort(grp[s.y[tr]],kind='stable')]
        return tr,te
def play(S,arm,seed,stream,p,budget,day=100):
    tr,te=S.split(seed,stream)
    if arm=='awake': arm,day='random',1   # the same number of random replays, but a few after every case, with no sleep phase
    if arm=='linucb': r,W,w=linucb(S.H[tr],S.L[tr],S.y[tr],p['prior'],p['bonus'],p['ridge'])
    else: r,W,w=run(S.H[tr],S.L[tr],S.y[tr],te,seed,ARMS.index(arm),p['rate'],p['prior'],p['bonus'],float(budget),day,p['alpha'],p['mix'],p['shrink'])
    hit=(np.nan_to_num(S.H[te]@W.T+p['prior']*S.L[te]).argmax(1)==S.y[te])
    return r.mean(), float(hit.mean()), w, (tr,r,te,hit)
def settings(n,seed=1):
    g=np.random.default_rng(seed); return [dict(rate=float(10**g.uniform(-1.5,.2)),prior=float(10**g.uniform(-2.5,-.3)),bonus=float(g.choice([0,.1,.2,.3,.5,.8])),alpha=float(g.choice([.3,.5,.7,1,1.5])),mix=float(g.choice([.2,.4,.6,.8,1.])),shrink=float(g.choice([.003,.01,.03,.1])),ridge=float(10**g.uniform(-2,.5))) for _ in range(n)]
