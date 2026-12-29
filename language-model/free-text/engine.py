"""Qwen2.5-1.5B-Instruct in plain PyTorch. Many learners share the frozen lower layers in one batch; each owns its top two layers."""
import os; os.environ.setdefault('ONEDNN_PRIMITIVE_CACHE_CAPACITY','64')
import math, numpy as np, torch, torch.nn.functional as F
from safetensors import safe_open
from tokenizers import Tokenizer
NL,D,NH,NKV=28,1536,12,2; HD=D//NH; BF=torch.bfloat16; TOP=2; END=151645
P=['self_attn.q_proj','self_attn.k_proj','self_attn.v_proj','self_attn.o_proj','mlp.gate_proj','mlp.up_proj','mlp.down_proj']
f=safe_open(os.environ.get('MODEL','/tmp/m/q15')+'/model.safetensors','pt'); tok=Tokenizer.from_file('/tmp/m/q15/tokenizer.json')
enc=lambda t: tok.encode(t,add_special_tokens=False).ids; dec=lambda i: tok.decode(i)
E=f.get_tensor('model.embed_tokens.weight').to(BF); NORM=f.get_tensor('model.norm.weight').float()
def weights(i,kind):
    p=f'model.layers.{i}.'; w={n:f.get_tensor(p+n+'.weight').to(kind).clone() for n in P}
    for n in P[:3]: w[n+'.b']=f.get_tensor(p+n+'.bias').to(BF)
    w['n1']=f.get_tensor(p+'input_layernorm.weight').float(); w['n2']=f.get_tensor(p+'post_attention_layernorm.weight').float(); return w
PACK=torch.ops.mkldnn._reorder_linear_weight; MUL=torch.ops.mkldnn._linear_pointwise
def packed(w): return {n:(PACK(v,8) if n in P else v) for n,v in w.items()}
LOW=[packed(weights(i,BF)) for i in range(NL-TOP)]; HEAD=PACK(E,8)
def fresh(kind=torch.float32): return [weights(i,kind) for i in range(NL-TOP,NL)]
def rms(x,w): x=x.float(); return x*torch.rsqrt(x.pow(2).mean(-1,keepdim=True)+1e-6)*w
def rope(pos): t=pos[...,None].float()/(1e6**(torch.arange(0,HD,2).float()/HD)); t=torch.cat([t,t],-1)[:,None]; return t.cos(),t.sin()
def rot(x,cs): x=x.float(); a,b=x.chunk(2,-1); return (x*cs[0]+torch.cat([-b,a],-1)*cs[1]).to(BF)
def layer(x,w,mask,cs,kv=None,at=0):
    """x: B x T x D. kv: preallocated keys and values, written from position `at`"""
    B,T,_=x.shape; lin=lambda h,n: MUL(h.to(BF),w[n],w.get(n+'.b'),'none',[],'') if w[n].is_mkldnn else F.linear(h.to(BF),w[n].to(BF),w.get(n+'.b')); h=rms(x,w['n1'])
    q=rot(lin(h,P[0]).view(B,T,NH,HD).transpose(1,2),cs); k=rot(lin(h,P[1]).view(B,T,NKV,HD).transpose(1,2),cs); v=lin(h,P[2]).view(B,T,NKV,HD).transpose(1,2)
    if kv is not None: kv[0][:,:,at:at+T]=k; kv[1][:,:,at:at+T]=v; k,v=kv
    k=k.repeat_interleave(NH//NKV,1); v=v.repeat_interleave(NH//NKV,1)
    a=F.scaled_dot_product_attention(q,k,v,attn_mask=mask).transpose(1,2).reshape(B,T,D)
    x=x+lin(a,P[3]).float(); h=rms(x,w['n2']); return x+lin(F.silu(lin(h,P[4]))*lin(h,P[5]),P[6]).float()
def store(B,L): return [torch.zeros(B,NKV,L,HD,dtype=BF) for _ in (0,1)]
@torch.no_grad()
def write(prompts,tops,temp,rng,most=48,pad=64):
    """one prompt per learner. Returns, per learner: written tokens, and the lower layers' output for prompt plus answer."""
    B=len(prompts); T=-(-max(map(len,prompts))//pad)*pad; L=T+most; ids=torch.zeros(B,T,dtype=torch.long); live=torch.zeros(B,L,dtype=torch.bool)
    for b,p in enumerate(prompts): ids[b,T-len(p):]=torch.tensor(p); live[b,T-len(p):]=True
    pos=(live.long().cumsum(1)-1).clamp(min=0); low=[store(B,L) for _ in LOW]; high=[[store(1,L) for _ in range(TOP)] for _ in tops]; tops=[[{n:(v.to(BF) if n in P else v) for n,v in w.items()} for w in t] for t in tops]
    tri=torch.ones(T,L,dtype=torch.bool).tril(); m=(tri[None]&live[:,None])[:,None]; m=m|torch.eye(T,L,dtype=torch.bool); x=E[ids].float(); out=[[] for _ in prompts]; H=[[] for _ in prompts]; done=[False]*B; at=0
    for s in range(most+1):
        n=x.shape[1]; cs=rope(pos[:,at:at+n])
        for w,kv in zip(LOW,low): x=layer(x,w,m,cs,kv,at)
        nxt=torch.zeros(B,dtype=torch.long); last=torch.zeros(B,D)
        for b in range(B):
            if done[b]: continue
            y=x[b:b+1]; H[b].append(y[0,T-len(prompts[b]):].half().clone() if s==0 else y[0].half().clone())
            if s==most: continue
            for w,kv in zip(tops[b],high[b]): y=layer(y,w,m[b:b+1],(cs[0][b:b+1],cs[1][b:b+1]),kv,at)
            last[b]=y[0,-1]
        if s==most: break
        Z=MUL(rms(last,NORM).to(BF),HEAD,None,'none',[],'').float()
        for b in range(B):
            if done[b]: continue
            z=Z[b]
            if temp[b]>0: z=z/temp[b]-torch.log(-torch.log(torch.from_numpy(rng[b].random(len(z))).float().clamp(1e-9,1-1e-7)))
            t=int(z.argmax()); out[b].append(t); nxt[b]=t; done[b]=t==END
        if all(done): break
        x=E[nxt][:,None].float(); at=T+s; m=(torch.arange(L)[None]<=at)[None,None]&live[:,None,None]
    return out,[torch.cat(h)[:len(prompts[b])+len(out[b])-1] for b,h in enumerate(H)]
def logp(top,items,pad=64,gen=16):
    """items: (lower output for prompt + answer without its last token, answer tokens). Log-probability of every answer token, batched."""
    T=-(-max(len(h) for h,_ in items)//pad)*pad; B=len(items); x=torch.zeros(B,T,D); live=torch.zeros(B,T,dtype=torch.bool)
    for b,(h,a) in enumerate(items): x[b,T-len(h):]=h.float(); live[b,T-len(h):]=True
    pos=(live.long().cumsum(1)-1).clamp(min=0); cs=rope(pos); m=(torch.ones(T,T,dtype=torch.bool).tril()[None]&live[:,None])[:,None]|torch.eye(T,dtype=torch.bool)
    for w in top: x=layer(x,w,m,cs)
    G=-(-max(len(a) for _,a in items)//gen)*gen; tg=torch.zeros(B,G,dtype=torch.long); on=torch.zeros(B,G)
    for b,(_,a) in enumerate(items): tg[b,G-len(a):]=torch.tensor(a); on[b,G-len(a):]=1
    z=F.linear(rms(x[:,T-G:],NORM).to(BF),E).float(); return (torch.log_softmax(z,-1).gather(2,tg[...,None])[...,0]*on), on.sum(1)
