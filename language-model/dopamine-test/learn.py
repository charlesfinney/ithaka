"""One patient at a time: the model answers, learns only whether the answer was right, and one number changes its weights.
   change = rate x signal x (gradient of the log-probability of the answer it gave)
The arms differ only in the signal."""
import sys, json
from lm import *
TOP=CACHE+'/top2.safetensors'   # the last two layers, copied out of the model file to save memory
class Data:
    def __init__(s,split,L=2):
        s.C=Cases(split,options()); s.where={}; s.L=L; s.X=[]; s.head=None
        import glob
        for p,f in enumerate(sorted(glob.glob(f'{CACHE}/{split}-{L}-*.npz'))):
            z=np.load(f); s.X.append(np.load(f[:-4]+'.x.npy',mmap_mode='r')); s.head=torch.from_numpy(z['head']).contiguous()
            for j,i in enumerate(z['I']): s.where[int(i)]=(p,int(z['off'][j]),int(z['off'][j+1]),z['s'][z['so'][j]:z['so'][j+1]])
    def x(s,i): p,a,b,_=s.where[i]; return torch.from_numpy(np.array(s.X[p][a:b])).float()
    def padded(s,i,q=64):
        """same case with empty positions at the end, so that lengths repeat and PyTorch does not hoard memory for every new shape"""
        z=s.C.items[i]; T=len(z['ids']); n=-T%q; o=torch.cat([z['own'],torch.full((n,),-2)]); m=torch.ones(T+n,T+n,dtype=torch.bool).tril()&((o[None]==-1)|(o[None]==o[:,None])); m[T:]=False; m|=torch.eye(T+n,dtype=torch.bool)
        k=-len(z['at'])%16; w=dict(z,at=torch.cat([z['at'],z['at'][:1].expand(k)]),tg=torch.cat([z['tg'],z['tg'][:1].expand(k)]),wh=torch.cat([z['wh'],torch.full((k,),len(z['c']))]))
        return w,m,rope(torch.cat([z['pos'],torch.zeros(n,dtype=z['pos'].dtype)])),F.pad(s.x(i),(0,0,0,n))
    def frozen(s,i): return s.where[i][3]
class Critic:
    """expected reward of the answer given: logistic, from the model's own state and its own confidence; learns from the same signal"""
    def __init__(s,rate): s.w=np.zeros(D+2); s.w[1]=1.; s.rate=rate
    def phi(s,h,lp): h=h-h.mean(); return np.concatenate([[1.,lp-math.log(max(1e-6,1-math.exp(lp)))],h/np.linalg.norm(h)])
    def value(s,f): return 1/(1+math.exp(-max(-20,min(20,s.w@f))))
    def learn(s,f,d): s.w+=s.rate*d*f*np.r_[.1,.1,np.ones(D)]
def run(data,order,signal,rate,K=2,temp=1.,explore=0.,critic=1.,seed=0,log=None,clip=0.,norms=[]):
    rng=np.random.default_rng(seed); f=safe_open(TOP if data.L==2 else MODEL+'/model.safetensors','pt'); fro=[layer_weights(i,f,False) for i in range(NL-data.L,NL-K)]; pl=[layer_weights(i,f,True) for i in range(NL-K,NL)]; norm=f.get_tensor('model.norm.weight').float()
    par=[w[n].requires_grad_(True) for w in pl for n in NAMES]; cr=Critic(critic); mean=.4; past=[]; out=[]
    for t,i in enumerate(order):
        z,m,cs,x=data.padded(i); y=z['c'].index(data.C.y[i])
        with torch.no_grad():
            for w in fro: x=layer(x,w,m,cs)
        for w in pl: x=layer(x,w,m,cs)
        s=scores(x,z,norm,data.head); lp=torch.log_softmax(s/temp,0); p=lp.detach().exp().double().numpy()
        if explore>0: q=np.log(p+1e-30)/explore; q=np.exp(q-q.max()); a=int(rng.choice(len(p),p=q/q.sum()))
        else: a=int(p.argmax())
        r=float(a==y); h=rms(x[z['n']-1].detach(),norm).numpy().astype(float); phi=cr.phi(h,min(-1e-6,float(lp[a].detach()))); v=cr.value(phi)
        if signal=='frozen': d=0.
        elif signal=='dopamine': d=r-v
        elif signal=='own': d=r-float(p[a])
        elif signal.startswith('reward'): d=r-float(signal[6:] or 0)*(1-r)
        elif signal=='average': d=r-mean
        elif signal=='shuffled': d=past[rng.integers(max(0,len(past)-100),len(past))] if past else 0.
        elif signal=='told': d=1.
        past.append(r-v); mean+=.02*(r-mean); cr.learn(phi,r-v)
        out.append((int(i),int(z['c'][a]),int(r),round(float(p[a]),4),round(v,4),int(p.argmax()==y)))
        if d and rate:
            (lp[y] if signal=='told' else lp[a]).backward()
            with torch.no_grad():
                g=math.sqrt(sum(float(w.grad.pow(2).sum()) for w in par)); k=min(1.,clip/(g+1e-9)) if clip else 1.; norms.append(g)
                for w in par: w.add_(w.grad,alpha=rate*d*k); w.grad=None
        if log and t%log==log-1: o=np.array(out[-log:]); print(t+1,'right',round(o[:,2].mean(),3),'greedy',round(o[:,5].mean(),3),'expected',round(o[:,4].mean(),3),flush=True)
    return out
