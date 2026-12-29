import sys,time; from task import *; from engine import *
torch.set_num_threads(4); C=cases('validation',int(sys.argv[1])); base=fresh(BF); B=int(sys.argv[2]); ok=[]; t=time.time(); G=np.random.default_rng(0)
for i in range(0,len(C),B):
    c=C[i:i+B]; o,H=write([enc(prompt(r)) for r in c],[base]*len(c),[0]*len(c),[G]*len(c))
    for r,a in zip(c,o):
        s=dec(a); k=right(r,s); ok.append(k)
        if i<12: print(k,r['question'],'\n   ',s,'\n   ',r['sql']['human_readable'])
    if i==0:
        for g in (0,1):
            it=[(H[b],o[b]) for b in range(4)]; w=fresh(); [w_[n].requires_grad_(True) for w_ in w for n in P]; u=time.time(); l,n=logp(w,it); (l.sum(1)/n).sum().backward(); print('learn4',round(time.time()-u,2),(l.sum(1)).tolist())
print('right',np.mean(ok),len(ok),'s/case',(time.time()-t)/len(ok), 'tokens',np.mean([len(enc(prompt(r))) for r in C]))
