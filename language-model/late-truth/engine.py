"""Small open model on a CPU: greedy choice among the 49 diagnoses, with the probability of the choice."""
import os; os.environ['OPENVINO_TELEMETRY_DISABLED']='1'
import numpy as np, openvino as ov
from tokenizers import Tokenizer
class Engine:
    def __init__(s,d,options,threads=4,listed=True):
        s.think='<think>\n\n</think>\n\n' if 'Qwen3' in d else ''
        s.tok=Tokenizer.from_file(d+'/tokenizer.json')
        c=ov.Core(); s.m=c.compile_model(d+'/openvino_model.xml','CPU',{'PERFORMANCE_HINT':'LATENCY','INFERENCE_NUM_THREADS':threads}); s.r=s.m.create_infer_request()
        s.options=options; s.opt=[s.enc(o)+[151645] for o in options]
        s.prefix=s.enc('<|im_start|>system\nYou are a doctor. Choose the one most likely diagnosis for the patient. Answer only with the name of the diagnosis'+(', from this list:\n'+'\n'.join(options) if listed else '.')+'<|im_end|>\n<|im_start|>user\n')
        s.P=len(s.prefix); s.r.reset_state(); s.fwd(np.array([s.prefix]),np.ones((1,s.P),int),np.arange(s.P)[None],np.zeros(1,np.int32))
        s.saved=[(x.name,ov.Tensor(np.array(x.state.data))) for x in s.r.query_state()]
    def enc(s,t): return s.tok.encode(t,add_special_tokens=False).ids
    def fwd(s,ids,mask,pos,beam):
        s.r.infer({'input_ids':ids.astype(np.int64),'attention_mask':mask.astype(np.int64),'position_ids':pos.astype(np.int64),'beam_idx':beam}); return s.r.get_output_tensor(0).data
    def ask(s,texts,cand=None):
        """texts: user messages. Returns [(option index, probability)]"""
        T=[s.enc(t+'<|im_end|>\n<|im_start|>assistant\n'+s.think) for t in texts]; B=len(T); L=max(map(len,T))
        sv=dict(s.saved)
        for x in s.r.query_state(): x.state=sv[x.name]
        ids=np.full((B,L),151643); mask=np.zeros((B,s.P+L),int); mask[:,:s.P]=1; pos=np.zeros((B,L),int)
        for i,t in enumerate(T): n=len(t); ids[i,L-n:]=t; mask[i,s.P+L-n:]=1; pos[i,L-n:]=np.arange(s.P,s.P+n)
        lg=s.fwd(ids,mask,pos,np.zeros(B,np.int32))[:,-1].astype(np.float64)
        alive=[list(c) for c in cand] if cand else [list(range(len(s.opt))) for _ in T]; lp=np.zeros(B); step=0; nxt=pos[:,-1]+1
        while True:
            ch=np.full(B,151643)
            for i in range(B):
                if len(alive[i])==1: continue
                c=sorted({s.opt[o][step] for o in alive[i]}); v=lg[i,c]; v=v-v.max(); p=np.exp(v)/np.exp(v).sum(); j=int(p.argmax()); lp[i]+=np.log(p[j]); ch[i]=c[j]
                alive[i]=[o for o in alive[i] if s.opt[o][step]==c[j]]
            if all(len(a)==1 for a in alive): return [(a[0],float(np.exp(l))) for a,l in zip(alive,lp)]
            mask=np.concatenate([mask,np.ones((B,1),int)],1); lg=s.fwd(ch[:,None],mask,nxt[:,None],np.arange(B,dtype=np.int32))[:,-1].astype(np.float64); nxt=nxt+1; step+=1
