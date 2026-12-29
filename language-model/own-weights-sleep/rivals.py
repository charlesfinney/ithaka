"""Rivals that leave the model frozen. They see the same rewards, in the same order.
feat(): last hidden state of the frozen model for each case. bandit(): a separate linear learner on that state (LinUCB, as in OLIVIA, arXiv:2605.11169).
nearest(): repeat the answer that was right for the most similar earlier patient. counts(): success rate per diagnosis, no look at the patient."""
import json
from lm import *
from learn import Data
def feat(split):
    d=Data(split); f=safe_open(MODEL+'/model.safetensors','pt'); W=[layer_weights(i,f,False) for i in range(NL-d.L,NL)]; norm=f.get_tensor('model.norm.weight').float(); H=[]
    with torch.no_grad():
        for i,z in enumerate(d.C.items):
            m,cs=d.C.geo(i); n=z['n']; m=m[:n,:n]; cs=(cs[0][:n],cs[1][:n]); x=d.x(i)[:n]
            for w in W: x=layer(x,w,m,cs)
            H.append(rms(x[-1:],norm)[0].numpy())
    np.savez(f'{CACHE}/{split}-feat.npz',H=np.stack(H),y=d.C.y,c=np.array([','.join(map(str,z['c'])) for z in d.C.items]),s=np.array([','.join(f'{v:.4f}' for v in d.frozen(i)) for i in range(len(H))]))
class Bench:
    def __init__(s,split,dim=256):
        z=np.load(f'{CACHE}/{split}-feat.npz'); p=np.load(f'{CACHE}/validate-feat.npz')['H']; mu=p.mean(0); V=np.linalg.svd(p-mu,full_matrices=False)[2][:dim]
        H=(z['H']-mu)@V.T; s.H=np.c_[H/np.linalg.norm(H,axis=1,keepdims=True),np.ones(len(H))]; s.y=z['y']; s.c=[np.array(list(map(int,a.split(',')))) for a in z['c']]; s.lp=[]
        for a in z['s']: v=np.array(list(map(float,a.split(',')))); v-=v.max(); s.lp.append(v-np.log(np.exp(v).sum()))
        R=load(split); from collections import Counter; df=Counter(e for r in R for e in set(r['EVIDENCES'])); vi={e:i for i,e in enumerate(sorted(df))}; X=np.zeros((len(R),len(vi)))
        for i,r in enumerate(R):
            for e in set(r['EVIDENCES']): X[i,vi[e]]=np.log(len(R)/df[e])+.1
        X/=np.linalg.norm(X,axis=1,keepdims=True); s.S=X@X.T; s.SH=s.H[:,:-1]@s.H[:,:-1].T; s.A=49
def bandit(b,order,prior=.1,bonus=.1,ridge=.1,told=False):
    d=b.H.shape[1]; n=80; Ai=np.stack([np.eye(d,dtype=np.float32)/np.float32(ridge)]*n); B=np.zeros((n,d),np.float32); out=[]; whole=all(len(c)==c[-1]+1 for c in b.c); HH=b.H.astype(np.float32)
    for i in order:
        h,c=HH[i],b.c[i]; Ah=(Ai[:len(c)] if whole else Ai[c])@h; q=np.einsum('ij,ij->i',Ah,B[c]); u=np.sqrt(np.maximum(0,Ah@h)); j=int((prior*b.lp[i]+q+bonus*u).argmax()); a=c[j]; r=int(a==b.y[i]); out.append((int(i),int(a),r))
        for a_,r_,v in ([(k,int(k==b.y[i]),Ah[x]) for x,k in enumerate(c)] if told else [(a,r,Ah[j])]): Ai[a_]-=np.outer(v,v)/(1+v@h); B[a_]+=r_*h
    return out
def nearest(b,order,sim='codes'):
    S=b.S if sim=='codes' else b.SH; mem=[]; out=[]
    for i in order:
        c=set(b.c[i].tolist()); a=None
        if mem:
            for k in sorted(mem,key=lambda k:-S[i,k[0]]):
                if k[1] in c: a=k[1]; break
        if a is None: a=int(b.c[i][b.lp[i].argmax()])
        r=int(a==b.y[i]); out.append((int(i),a,r)); mem+=[(i,a)]*r
    return out
def counts(b,order,prior=.1,bonus=.1):
    n=np.zeros(80); w=np.zeros(80); out=[]
    for t,i in enumerate(order):
        c=b.c[i]; q=(w[c]+1)/(n[c]+2)+bonus*np.sqrt(np.log(t+2)/(n[c]+1)); a=int(c[(prior*b.lp[i]+q).argmax()]); r=int(a==b.y[i]); out.append((int(i),a,r)); n[a]+=1; w[a]+=r
    return out
if __name__=='__main__': torch.set_num_threads(int(os.environ.get('T','4'))); feat(sys.argv[1])
