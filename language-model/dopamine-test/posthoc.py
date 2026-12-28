"""AFTER the scored run, prompted by its result: did sleep beat the bandit only because the bandit explored in another way or was tuned too little?
Same bandit, but with the exploration bonus of version B (bonus / sqrt(times this answer was given + 1)), 120 more settings on practice cases, best one scored on the same 40 test orders."""
from tune import *
def bandit2(b,order,prior,bonus,ridge,count):
    d=b.H.shape[1]; Ai=np.stack([np.eye(d,dtype=np.float32)/np.float32(ridge)]*80); B=np.zeros((80,d),np.float32); n=np.zeros(80); out=[]; whole=all(len(c)==c[-1]+1 for c in b.c); HH=b.H.astype(np.float32)
    for i in order:
        h,c=HH[i],b.c[i]; Ah=(Ai[:len(c)] if whole else Ai[c])@h; u=1/np.sqrt(n[c]+1) if count else np.sqrt(np.maximum(0,Ah@h)); j=int((prior*b.lp[i]+np.einsum('ij,ij->i',Ah,B[c])+bonus*u).argmax()); a=c[j]; r=int(a==b.y[i]); out.append(r); n[a]+=1; v=Ah[j]; Ai[a]-=np.outer(v,v)/(1+v@h); B[a]+=r*h
    return np.array(out)
if __name__=='__main__':
    which=sys.argv[1]; b=bench(which,'bandit','practice'); g=np.random.default_rng(2); O=[np.random.default_rng(100+o).permutation(len(b.y)) for o in range(4)]; R=[]
    for t in range(120):
        p=dict(prior=float(10**g.uniform(-3,-.5)),bonus=float(g.choice([.05,.1,.2,.3,.5,.8,1.2,2.])),ridge=float(10**g.uniform(-2,.5)),count=t%2); R.append((float(np.mean([bandit2(b,o,**p)[100:].mean() for o in O])),p))
    R.sort(key=lambda r:-r[0]); b=bench(which,'bandit','test'); n=len(b.y); p=R[0][1]; O=np.stack([np.random.default_rng(9000+k).permutation(n) for k in range(40)]); S=np.stack([bandit2(b,o,**p) for o in O]).astype(np.int8)
    os.makedirs('posthoc',exist_ok=True); np.savez_compressed(f'posthoc/bandit2-{which}.npz',order=O.astype(np.int16),right=S); z=np.load(f'raw/sleep-{which}.npz')
    f=lambda r,o:np.array([r[k][np.argsort(o[k])] *(np.argsort(o[k])>=100) for k in range(40)]).sum(0)/np.array([(np.argsort(o[k])>=100) for k in range(40)]).sum(0)
    d=f(z['right'],z['order'])-f(S,O); q=np.random.default_rng(0); x=[d[q.integers(0,n,n)].mean() for _ in range(10000)]; print(json.dumps(dict(data=which,practice=round(R[0][0],4),settings=p,test=round(float(S[:,100:].mean())*100,1),sleep_minus_bandit=round(float(d.mean())*100,1),interval99=[round(float(v)*100,1) for v in np.percentile(x,[.5,99.5])])),flush=True)
