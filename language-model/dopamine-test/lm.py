"""Qwen2.5-1.5B-Instruct in plain PyTorch. The lower layers stay frozen and their output is saved once per case.
The top K layers can change. Every candidate diagnosis is scored in one pass: all share the patient text, none sees another."""
import json, os, sys, ast, time, math
import numpy as np, torch, torch.nn.functional as F
from safetensors import safe_open
from tokenizers import Tokenizer
import pyarrow.parquet as pq
MODEL=os.environ.get('MODEL','/tmp/m/q15'); DATA=os.environ.get('DATA','/tmp/d'); CACHE=os.environ.get('CACHE','/tmp/dop')
NL,D,NH,NKV=28,1536,12,2; HD=D//NH; BF=torch.bfloat16
NAMES=['self_attn.q_proj','self_attn.k_proj','self_attn.v_proj','self_attn.o_proj','mlp.gate_proj','mlp.up_proj','mlp.down_proj']
def load(split):
    R=pq.read_table(f'{DATA}/ddx-{split}.parquet').to_pylist()
    for r in R:
        for k in ('EVIDENCES','EVIDENCES_ENG','DIFFERENTIAL_DIAGNOSIS'): r[k]=ast.literal_eval(r[k]) if isinstance(r[k],str) else r[k]
    return R
def text(r): return f"{'Female' if r['SEX']=='F' else 'Male'}, {r['AGE']}: "+'; '.join(dict.fromkeys(r['EVIDENCES_ENG']))
def cands(r): return sorted({x[0] for x in r['DIFFERENTIAL_DIAGNOSIS']}|{r['PATHOLOGY']})
def options(): return sorted({o for s in ('validate','test') for r in load(s) for o in cands(r)})
def layer_weights(i,f,plastic=True):
    p=f'model.layers.{i}.'; w={n:f.get_tensor(p+n+'.weight').to(torch.float32 if plastic else BF) for n in NAMES}
    for n in NAMES[:3]: w[n+'.b']=f.get_tensor(p+n+'.bias').float()
    w['n1']=f.get_tensor(p+'input_layernorm.weight').float(); w['n2']=f.get_tensor(p+'post_attention_layernorm.weight').float(); return w
def rms(x,w): x=x.float(); return x*torch.rsqrt(x.pow(2).mean(-1,keepdim=True)+1e-6)*w
def rope(pos):
    t=pos[:,None].float()/(1e6**(torch.arange(0,HD,2).float()/HD)); t=torch.cat([t,t],1); return t.cos(),t.sin()
def rot(x,cs): a,b=x.chunk(2,-1); return x*cs[0]+torch.cat([-b,a],-1)*cs[1]
def layer(x,w,mask,cs):
    """x: T x D (float32); weights may be float32 (plastic) or bf16 (frozen)"""
    T=len(x); lin=lambda h,n: F.linear(h.to(BF),w[n].to(BF)).float()+(w[n+'.b'] if n+'.b' in w else 0)
    h=rms(x,w['n1']); q=rot(lin(h,NAMES[0]).view(T,NH,HD).transpose(0,1),cs); k=rot(lin(h,NAMES[1]).view(T,NKV,HD).transpose(0,1),cs); v=lin(h,NAMES[2]).view(T,NKV,HD).transpose(0,1)
    k=k.repeat_interleave(NH//NKV,0); v=v.repeat_interleave(NH//NKV,0)
    a=F.scaled_dot_product_attention(q[None],k[None],v[None],attn_mask=mask)[0].transpose(0,1).reshape(T,D)
    x=x+lin(a,NAMES[3]); h=rms(x,w['n2']); return x+lin(F.silu(lin(h,NAMES[4]))*lin(h,NAMES[5]),NAMES[6])
class Cases:
    """token layout of every case: patient text, then each candidate as its own branch"""
    def __init__(s,split,opts):
        s.R=load(split); s.opts=opts; tok=Tokenizer.from_file(MODEL+'/tokenizer.json'); enc=lambda t: tok.encode(t,add_special_tokens=False).ids
        O=[enc(o)+[151645] for o in opts]; s.vocab=sorted({t for o in O for t in o}); vi={t:i for i,t in enumerate(s.vocab)}; s.y=[opts.index(r['PATHOLOGY']) for r in s.R]; s.items=[]
        for r in s.R:
            p=enc('<|im_start|>system\nYou are a doctor. Choose the one most likely diagnosis for the patient. Answer only with the name of the diagnosis.<|im_end|>\n<|im_start|>user\nPatient: '+text(r)+'\nDiagnosis?<|im_end|>\n<|im_start|>assistant\n')
            c=[opts.index(o) for o in cands(r)]; ids=list(p); pos=list(range(len(p))); own=[-1]*len(p); at,tg,wh=[],[],[]
            for j,o in enumerate(c):
                t=O[o]; at.append(len(p)-1); tg.append(vi[t[0]]); wh.append(j)
                for a in range(len(t)-1): at.append(len(ids)); tg.append(vi[t[a+1]]); wh.append(j); ids.append(t[a]); pos.append(len(p)+a); own.append(j)
            s.items.append(dict(ids=ids,pos=torch.tensor(pos),own=torch.tensor(own),c=c,at=torch.tensor(at),tg=torch.tensor(tg),wh=torch.tensor(wh),n=len(p)))
    def geo(s,i):
        z=s.items[i]; T=len(z['ids']); o=z['own']; return (torch.ones(T,T,dtype=torch.bool).tril()&((o[None]==-1)|(o[None]==o[:,None]))), rope(z['pos'])
def scores(x,z,norm,head):
    """log-probability of every candidate, over the tokens that occur in diagnosis names"""
    lp=torch.log_softmax(rms(x[z['at']],norm)@head,1).gather(1,z['tg'][:,None])[:,0]; return torch.zeros(len(z['c'])+1).index_add(0,z['wh'],lp)[:len(z['c'])]
def top(K):
    f=safe_open(MODEL+'/model.safetensors','pt'); return [layer_weights(i,f) for i in range(NL-K,NL)], f.get_tensor('model.norm.weight').float()
def cache(split,K,part=0,parts=1,limit=None):
    """run the frozen lower layers once per case"""
    opts=options(); C=Cases(split,opts); f=safe_open(MODEL+'/model.safetensors','pt'); E=f.get_tensor('model.embed_tokens.weight')
    Ws=[layer_weights(i,f,False) for i in range(NL)]
    norm=f.get_tensor('model.norm.weight').float(); head=E[C.vocab].float().T.contiguous(); X=[];S=[];t0=time.time(); I=list(range(len(C.items)))[:limit][part::parts]
    with torch.no_grad():
        for k,i in enumerate(I):
            z=C.items[i]; m,cs=C.geo(i); x=E[z['ids']].float()
            for l,w in enumerate(Ws):
                if l==NL-K: X.append(x.half().numpy())
                x=layer(x,w,m,cs)
            S.append(scores(x,z,norm,head).numpy())
            if k%100==0: print(k,round(time.time()-t0,1),flush=True)
    off=np.cumsum([0]+[len(x) for x in X]); np.save(f'{CACHE}/{split}-{K}-{part}.x.npy',np.concatenate(X)); np.savez(f'{CACHE}/{split}-{K}-{part}.npz',I=I,off=off,s=np.concatenate(S),so=np.cumsum([0]+[len(a) for a in S]),head=head.numpy())
    print('frozen model right:',np.mean([C.items[i]['c'][int(a.argmax())]==C.y[i] for i,a in zip(I,S)]),round(time.time()-t0))
def raise_cache(split,a,b,part,parts):
    """continue a saved run from the top a layers to the top b layers, so that learning runs start closer to the end"""
    import glob; C=Cases(split,options()); f=safe_open(MODEL+'/model.safetensors','pt'); Ws=[layer_weights(i,f,False) for i in range(NL-a,NL-b)]
    with torch.no_grad():
        p=sorted(glob.glob(f'{CACHE}/{split}-{a}-*.npz'))[part]; z=dict(np.load(p)); X=np.load(p[:-4]+'.x.npy',mmap_mode='r'); out=np.zeros_like(X)
        for j,i in enumerate(z['I']):
            m,cs=C.geo(i); u,v=z['off'][j],z['off'][j+1]; x=torch.from_numpy(np.array(X[u:v])).float()
            for w in Ws: x=layer(x,w,m,cs)
            out[u:v]=x.half().numpy()
    q=f'{CACHE}/{split}-{b}-{part}'; np.save(q+'.x.npy',out); np.savez(q+'.npz',**z)
if __name__=='__main__' and sys.argv[1]=='raise':
    torch.set_num_threads(int(os.environ.get('T','4'))); a=sys.argv; raise_cache(a[2],int(a[3]),int(a[4]),int(a[5]),2)
elif __name__=='__main__':
    torch.set_num_threads(int(os.environ.get('T','4'))); a=sys.argv; cache(a[1],int(a[2]),int(a[3]),int(a[4]),int(a[5]) if len(a)>5 else None)
