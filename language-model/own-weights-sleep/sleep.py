"""The model's own last two layers learn from right-or-wrong feedback, awake and asleep.
Awake: answer one patient, get right or wrong, change the weights once: rate x signal x gradient of the log-probability of the answer given.
Asleep: after each patient, relive `replay` random old patients with the answer given then and the reward received then. Same rule, but the signal is worked out afresh with today's weights.
signal: dopamine = reward - the model's present expectation for that answer; average = reward - running average; reward = reward, less a penalty for a wrong answer.
expect: critic = a small learned predictor; own = the model's own confidence in the answer."""
from learn import *
def live(data,order,signal,rate,replay=0,expect='critic',penalty=0.,temp=3.,explore=.3,seed=0):
    rng=np.random.default_rng(seed); f=safe_open(TOP,'pt'); W=[layer_weights(i,f,True) for i in (NL-2,NL-1)]; norm=f.get_tensor('model.norm.weight').float()
    par=[w[n].requires_grad_(True) for w in W for n in NAMES]; cr=Critic(1.); mean=.4; old=[]; out=[]
    def look(i):
        z,m,cs,x=data.padded(i)
        for w in W: x=layer(x,w,m,cs)
        lp=torch.log_softmax(scores(x,z,norm,data.head)/temp,0); return z,lp,rms(x[z['n']-1].detach(),norm).numpy().astype(float)
    def learn(lp,h,a,r):
        q=float(lp[a].detach()); phi=cr.phi(h,min(-1e-6,q)); v=cr.value(phi) if expect=='critic' else math.exp(q)
        d={'dopamine':r-v,'average':r-mean,'reward':r-penalty*(1-r),'frozen':0.}[signal]; cr.learn(phi,r-cr.value(phi))
        if d:
            lp[a].backward()
            with torch.no_grad():
                for w in par: w.add_(w.grad,alpha=rate*d); w.grad=None
        return v
    for i in order:
        z,lp,h=look(i); p=lp.detach().double().numpy(); q=np.exp((p-p.max())/explore); a=int(rng.choice(len(p),p=q/q.sum())); r=float(z['c'][a]==data.C.y[i])
        v=learn(lp,h,a,r); mean+=.02*(r-mean); out.append((int(i),int(z['c'][a]),int(r),round(float(np.exp(p[a])),4),round(v,4))); old.append((i,a,r))
        for k in (rng.integers(0,len(old),replay) if replay else ()): j,b,g=old[k]; z,lp,h=look(j); learn(lp,h,b,g)
    return out
if __name__=='__main__':   # practice: python sleep.py key=value ...
    import warnings; warnings.filterwarnings('ignore'); torch.set_num_threads(1); k=dict(a.split('=') for a in sys.argv[1:]); n=int(k.pop('n',400)); o=int(k.pop('o',0)); s=k.pop('signal'); e=k.pop('expect','critic'); rp=int(k.pop('replay',0)); k={a:float(b) for a,b in k.items()}
    d=Data('validate'); t=time.time(); a=np.array(live(d,np.random.default_rng(o).permutation(len(d.C.items))[:n],s,replay=rp,expect=e,**k)); print(' '.join(sys.argv[1:]),'| after100',round(float(a[100:,2].mean()),3),'quarters',[round(float(x[:,2].mean()),3) for x in np.array_split(a,4)],'s',round((time.time()-t)/n,2),flush=True)
