"""The anatomical version: the language model is the cortex and stays as it is. A new layer of weights, one row per diagnosis, reads its last hidden state,
like the cortex-to-striatum synapses in Luo (Fig 11-47). The layer's output is added to the model's own preference. One signal changes the row of the answer given:
    row += rate x signal x state."""
from rivals import *
def striatum(b,order,signal='dopamine',rate=1.,prior=.05,bonus=0.,seed=0,penalty=0.,decay=0.,replay=0):
    rng=np.random.default_rng(seed); d=b.H.shape[1]; W=np.zeros((80,d)); n=np.zeros(80); mean=.4; past=[]; out=[]; mem=[]
    for t,i in enumerate(order):
        h,c=b.H[i],b.c[i]; q=W[c]@h; s=prior*b.lp[i]+q+(bonus/np.sqrt(n[c]+1) if bonus else 0); j=int((s+1e-9*rng.random(len(c))).argmax()); a=c[j]; r=int(a==b.y[i]); n[a]+=1
        v=q[j]; past.append(r-v); mean+=.02*(r-mean)
        if signal=='told':
            for x,k in enumerate(c): W[k]+=rate*(int(k==b.y[i])-q[x])*h
        else:
            e={'dopamine':r-v,'reward':r-penalty*(1-r),'average':r-mean,'sign':np.sign(r-v)*.4,'shuffled':past[rng.integers(max(0,len(past)-100),len(past))]}[signal]
            if decay: W[a]*=1-decay
            W[a]+=rate*e*h
        out.append((int(i),int(a),r)); mem.append((h,a,r))
        for k in (rng.integers(0,len(mem),replay) if replay else ()): x,o,g=mem[k]; W[o]+=rate*((g-W[o]@x) if signal=='dopamine' else g-mean if signal=='average' else g-penalty*(1-g))*x   # sleep: relive old cases, with a fresh prediction error each time
    return out
