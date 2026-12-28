"""Screening bench for untried brain mechanisms. Every mechanism is ONE change to the same plastic layer (dopamine learner from striatum.py):
   score_k = prior*lp_k + q_k (+ bonus/sqrt(n_k+1)),  q_k = W_k.h,  after the answer a:  W_a += rate * (r - q_a) * h
python mech.py tune MECH patients|bank   (practice only)"""
import sys, json, numpy as np
from rivals import Bench, bandit
MECHS=['dopamine','ach','homeo','tag','habit','lat','expand','extinct','critical','fast']
SPACE=dict(ach=dict(beta=(-2.5,-.5)),homeo=dict(eps=(-3,-.5)),tag=dict(tau=(.5,2.5),theta=(-1.3,-.1)),habit=dict(lam=(-1,0)),lat=dict(lam=(-1.5,.3)),
           expand=dict(m=(3.,3.6),kfrac=(-1.7,-.7)),extinct=dict(neg=(-1,1)),critical=dict(t0=(1,3),pw=(-1,0)),fast=dict(fr=(-1,.5),fd=(-2,-.3)))
def expand_feats(H,m,kfrac,seed=7):
    rng=np.random.default_rng(seed); d=H.shape[1]-1; R=(rng.random((d,m))<6/d)*rng.choice([-1.,1.],(d,m))   # each Kenyon/granule cell samples ~6 inputs
    Z=H[:,:-1]@R; k=max(1,int(kfrac*m)); th=np.partition(Z,-k,axis=1)[:,-k][:,None]; Z=np.where(Z>=th,Z,0.)                 # lateral inhibition: k winners take all
    Z/=np.linalg.norm(Z,axis=1,keepdims=True)+1e-9; return np.c_[Z,np.ones(len(Z))]
def learner(b,order,mech='dopamine',rate=1.,prior=.05,bonus=0.,seed=0,H=None,**p):
    rng=np.random.default_rng(seed); H=b.H if H is None else H; d=H.shape[1]; W=np.zeros((80,d)); n=np.zeros(80); out=[]
    U=np.full(80,.25); T=np.zeros((80,d)); N=np.zeros((80,d)); Fw=np.zeros((80,d)); recent=[]
    for t,i in enumerate(order):
        h,c=H[i],b.c[i]; Q=(W+T-N+Fw)[c]@h
        s=prior*b.lp[i]+Q+(bonus/np.sqrt(n[c]+1) if bonus else 0); j=int((s+1e-9*rng.random(len(c))).argmax()); a=c[j]; r=int(a==b.y[i]); n[a]+=1; v=Q[j]; e=r-v; eta=rate
        if mech=='ach': eta=rate*U[a]/.25; U[a]+=p['beta']*(e*e-U[a])                       # acetylcholine: rate follows the row's expected uncertainty
        if mech=='habit':                                                                      # habituation: familiar inputs teach less
            f=max([float(h[:-1]@x) for x in recent[-50:]],default=0.); eta=rate*max(0.,1-p['lam']*max(0.,f)); recent.append(h[:-1])
        if mech=='critical': eta=rate*(p['t0']/(p['t0']+t))**p['pw']                            # critical period: plasticity closes with experience
        if mech=='tag':                                                                        # synaptic tagging and capture
            T[a]+=eta*e*h
            if abs(e)>p['theta']: W+=T; T[:]=0                                                  # strong event: tags captured into lasting weights
            else: T*=1-1/p['tau']
        elif mech=='extinct':                                                                  # extinction: losses build a separate inhibitory memory
            if e>=0: W[a]+=eta*e*h
            else: N[a]+=eta*p['neg']*(-e)*h
        elif mech=='fast':                                                                     # short-term facilitation: fast decaying copy
            W[a]+=eta*e*h; Fw[a]+=eta*p['fr']*e*h; Fw*=1-p['fd']
        else:
            W[a]+=eta*e*h
        if mech=='lat' and r:                                                                  # lateral inhibition: a confirmed winner silences its rivals
            for x,k in enumerate(c):
                if k!=a: W[k]+=eta*p['lam']*(0-Q[x])*h
        if mech=='homeo':                                                                      # homeostatic scaling: rows drift multiplicatively toward the common strength
            nr=np.linalg.norm(W,axis=1); used=nr>0
            if used.sum()>1: W[used]*=((nr[used].mean()/nr[used])**p['eps'])[:,None]
        out.append((int(i),int(a),r))
    return out
def sample(mech,g):
    p=dict(rate=float(10**g.uniform(-1.5,.3)),prior=float(10**g.uniform(-3,-.5)),bonus=float(g.choice([0,.1,.2,.3,.5,.8])))
    for k,(lo,hi) in SPACE.get(mech,{}).items(): p[k]=float(10**g.uniform(lo,hi))
    if mech=='expand': p['m']=int(p['m'])
    return p
def bench(which,part):
    if which=='bank':
        from bank import Bank; return Bank('test' if part=='test' else 'practice')
    return Bench('test' if part=='test' else 'validate')
_cache={}
def play(b,mech,order,p,seed=0):
    if mech=='bandit': return bandit(b,order,p['prior'],p['bonus'],p['ridge'])
    H=None
    if mech=='expand':
        key=(id(b),p['m'],round(p['kfrac'],5))
        if key not in _cache: _cache[key]=expand_feats(b.H,p['m'],p['kfrac'])
        H=_cache[key]
    q={k:v for k,v in p.items() if k not in ('m','kfrac','ridge')}; return learner(b,order,mech,seed=seed,H=H,**q)
def score(b,mech,p,seeds):
    return float(np.mean([np.array([x[2] for x in play(b,mech,np.random.default_rng(s).permutation(len(b.y)),p,seed=s)])[100:].mean() for s in seeds]))
if __name__=='__main__':
    _,cmd,mech,which=sys.argv[:4]; b=bench(which,'practice'); g=np.random.default_rng(1); R=[]
    for _ in range(60):
        p=sample(mech,g)
        if mech=='bandit': p=dict(prior=p['prior'],bonus=p['bonus'],ridge=float(10**g.uniform(-2,.5)))
        R.append((score(b,mech,p,range(100,104)),p))
    R.sort(key=lambda r:-r[0]); best=R[0][1]; fresh=score(b,mech,best,range(200,208))
    print(json.dumps(dict(mech=mech,data=which,tuned=round(R[0][0],4),fresh_orders=round(fresh,4),best=best)),flush=True)
