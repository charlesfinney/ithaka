"""Ask the frozen model once for every possible log of up to 4 calls (4 tools, each worked or failed: 4,681 logs).
After that the model IS this table, and every simulation is exact and free. python table.py MODELDIR SET OUT.npy
A log is a number in base 8, oldest call first; one digit = 2 x tool + (1 if it worked)."""
import sys,os,time,json,hashlib,itertools,numpy as np
os.environ['MODEL']=sys.argv[1]
from engine import Engine; from prompts import make
def main(which,out,threads=4):
    N,head,end=make(which); E=Engine([' '+n for n in N],threads=threads); assert all(len(E.enc(' '+n))==1 for n in N)
    ev=[(a,r) for a in range(4) for r in (0,1)]; line=np.array([E.enc(f'- {N[a]}: '+('worked' if r else 'failed')+'\n') for a,r in ev]); m=line.shape[1]; e=np.array(E.enc(end)); k=E.head(head); B2=8
    def go(ids,used,beam):                      # append tokens to every kept log; returns the scores at the last one
        B,n=ids.shape; lg=E.fwd(ids,np.ones((B,used+n)),np.tile(np.arange(used,used+n),(B,1)),np.asarray(beam))[:,-1]; return lg[:,E.L].astype(np.float32)
    T={}; t0=time.time(); none=np.array(E.enc('(none)\n')+E.enc(end)); E.head(head); T[()]=go(none[None],k,[0])[0]
    for d in (1,2,3):
        L=list(itertools.product(range(B2),repeat=d))
        for a in range(0,len(L),64):
            P=L[a:a+64]; E.head(head); s=go(np.array([np.r_[tuple(line[i] for i in p)+(e,)] for p in P]),k,np.zeros(len(P)))
            for p,x in zip(P,s): T[p]=x
    print('short logs done',len(T),round(time.time()-t0),flush=True)
    for n,(a,b) in enumerate(itertools.product(range(B2),repeat=2)):
        E.head(head); go(np.r_[line[a],line[b]][None],k,[0]); go(line,k+2*m,np.zeros(B2)); s=go(np.array([np.r_[line[d],e] for c in range(B2) for d in range(B2)]),k+3*m,np.repeat(np.arange(B2),B2))
        for j in range(B2*B2): T[a,b,j//B2,j%B2]=s[j]
        if n%8==0: print(n,len(T),round(time.time()-t0),flush=True)
    q=[tuple(int(v) for v in x) for x in np.random.default_rng(0).integers(0,B2,(12,4))]; E.head(head); s=go(np.array([np.r_[tuple(line[i] for i in p)+(e,)] for p in q]),k,np.zeros(12)); dc=lambda x:x-x.max(-1,keepdims=True); w=np.stack([T[p] for p in q])
    gap,same=float(np.abs(dc(s)-dc(w)).max()),float(np.mean(s.argmax(1)==w.argmax(1))); print('largest difference to plain prompts',gap,'same first choice',same)
    if gap>.01 or same<1: sys.exit('STOP: the table differs from plain prompts; nothing saved')
    X=np.full((5,B2**4,4),np.nan,np.float32)
    for p,x in T.items(): X[len(p),int(''.join(map(str,p)) or '0',8)]=x
    assert not any(np.isnan(X[d,:B2**d]).any() for d in range(5)); np.save(out,X)
    sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest(); M=sys.argv[1]
    json.dump({'job':which,'model_folder':os.path.basename(M.rstrip('/')),'sha256':{f:sha(M+'/'+f) for f in ('openvino_model.xml','openvino_model.bin','tokenizer.json')},'table_sha256':sha(out),'logs':len(T),'finished_utc':time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime()),'largest_difference_to_plain_prompts':gap},open(out+'.json','w'),indent=1)
    print('tokens per call by log length',[len(E.enc(head))+(len(none) if d==0 else d*m+len(e)) for d in range(5)]); print('done',round(time.time()-t0))
if __name__=='__main__': main(sys.argv[2],sys.argv[3])
