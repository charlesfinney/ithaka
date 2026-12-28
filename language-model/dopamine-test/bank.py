"""Second public benchmark, plain text: BANKING77 (Casanueva et al. 2020, arXiv:2003.04807; copy at huggingface.co/datasets/mteb/banking77). 77 kinds of customer request.
practice = 2,000 random messages of the training part; test = the 3,080 messages of the test part.
The frozen model's own preference = how close its state for the message is to its state for the name of each kind."""
from lm import *
from rivals import Bench
from collections import Counter
import re
def rows(split):
    R=[json.loads(l) for l in open(f"{DATA}/bank-{'test' if split=='test' else 'train'}.jsonl")]
    return R if split=='test' else [R[i] for i in np.random.default_rng(0).permutation(len(R))[:2000]]
def names(): return [n.replace('_',' ') for _,n in sorted({(r['label'],r['label_text']) for r in rows('test')})]
def states(T):
    f=safe_open(MODEL+'/model.safetensors','pt'); tok=Tokenizer.from_file(MODEL+'/tokenizer.json'); E=f.get_tensor('model.embed_tokens.weight'); Ws=[layer_weights(i,f,False) for i in range(NL)]; norm=f.get_tensor('model.norm.weight').float(); H=[]
    with torch.no_grad():
        for t in T:
            ids=tok.encode('<|im_start|>system\nYou sort messages from customers of a bank. Say in a few words what the customer wants.<|im_end|>\n<|im_start|>user\n'+t+'<|im_end|>\n<|im_start|>assistant\n',add_special_tokens=False).ids; n=len(ids); x=E[ids].float(); m=torch.ones(n,n,dtype=torch.bool).tril(); cs=rope(torch.arange(n))
            for w in Ws: x=layer(x,w,m,cs)
            H.append(rms(x[-1:],norm)[0].numpy())
    return np.stack(H)
class Bank(Bench):
    def __init__(s,split,dim=256,model=True):
        R=rows(split); s.y=np.array([r['label'] for r in R]); s.A=77; s.c=[np.arange(77)]*len(R); s.S=None
        if model:
            g=lambda q: np.concatenate([np.load(f'{CACHE}/bank-{q}-{p}.npy') for p in range(4)]); inv=lambda q,n: np.argsort(np.concatenate([np.arange(n)[p::4] for p in range(4)])); P=g('practice'); L=g('names')[inv('names',77)]; X=g(split)[inv(split,len(R))]
        else:
            w=lambda t:(lambda a:a+[x+' '+y for x,y in zip(a,a[1:])])(re.findall(r"[a-z']+",t.lower())); Tr=[w(r['text']) for r in rows('practice')]; df=Counter(x for t in Tr for x in set(t)); v={x:i for i,x in enumerate(sorted(x for x in df if df[x]>1))}
            def bag(T):
                M=np.zeros((len(T),len(v)))
                for i,t in enumerate(T):
                    for x,k in Counter(t).items():
                        if x in v: M[i,v[x]]=(1+np.log(k))*np.log(len(Tr)/df[x])
                return M/np.maximum(1e-9,np.linalg.norm(M,axis=1,keepdims=True))
            P,X,L=bag(Tr),bag([w(r['text']) for r in R]),bag([w(n) for n in names()])
        mu=P.mean(0)*model; V=np.linalg.svd(P-mu,full_matrices=False)[2][:dim]; f=lambda M:(lambda Z:Z/np.maximum(1e-9,np.linalg.norm(Z,axis=1,keepdims=True)))((M-mu)@V.T); s.H=np.c_[f(X),np.ones(len(X))]; s.lp=[z-z.max()-np.log(np.exp(z-z.max()).sum()) for z in 40*f(X)@f(L).T]
if __name__=='__main__':
    torch.set_num_threads(1); p=int(sys.argv[1])
    for q,T in (('names',names()),('practice',[r['text'] for r in rows('practice')]),('test',[r['text'] for r in rows('test')])): t=time.time(); np.save(f'{CACHE}/bank-{q}-{p}.npy',states(T[p::4])); print(q,round(time.time()-t),flush=True)
