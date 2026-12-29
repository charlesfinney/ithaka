"""A small language model on a CPU; the caller names its folder in MODEL. Prompt = fixed head (computed once) + tail. Returns the model's scores for the tool letters at the answer position."""
import os; os.environ['OPENVINO_TELEMETRY_DISABLED']='1'
import numpy as np, openvino as ov, openvino.opset13 as op, pickle
from tokenizers import Tokenizer
MODEL=os.environ['MODEL']
class Engine:
    def __init__(s,letters,cache=None,threads=4):
        s.tok=Tokenizer.from_file(MODEL+'/tokenizer.json'); c=ov.Core(); m=c.read_model(MODEL+'/openvino_model.xml')
        mm=m.output(0).get_node().input_value(0).get_node()          # keep only the last position before the output layer
        while mm.get_type_name()!='MatMul': mm=mm.input_value(0).get_node()
        sl=op.slice(mm.input_value(0),np.array([-1]),np.array([2**31-1]),np.array([1]),np.array([1])); mm.input(0).replace_source_output(sl.output(0)); m.validate_nodes_and_infer_types()
        s.r=c.compile_model(m,'CPU',{'PERFORMANCE_HINT':'LATENCY','INFERENCE_NUM_THREADS':threads}).create_infer_request()
        s.L=[s.enc(l)[0] for l in letters]; s.path=cache; s.C=pickle.load(open(cache,'rb')) if cache and os.path.exists(cache) else {}; s.H={}; s.new=0
    def enc(s,t): return s.tok.encode(t,add_special_tokens=False).ids
    def save(s): pickle.dump(s.C,open(s.path+'.tmp','wb')); os.replace(s.path+'.tmp',s.path)
    def fwd(s,ids,mask,pos,beam):
        s.r.infer({'input_ids':ids.astype(np.int64),'attention_mask':mask.astype(np.int64),'position_ids':pos.astype(np.int64),'beam_idx':beam.astype(np.int32)}); return s.r.get_output_tensor(0).data
    def head(s,h):
        if h not in s.H:
            t=np.array([s.enc(h)]); n=t.shape[1]; s.r.reset_state(); s.fwd(t,np.ones((1,n)),np.arange(n)[None],np.zeros(1)); s.H[h]=(n,{x.name:np.array(x.state.data) for x in s.r.query_state()})
        n,S=s.H[h]
        for x in s.r.query_state(): x.state=ov.Tensor(S[x.name])
        return n
    def __call__(s,prompts,batch=32):
        """prompts: (head, tail) pairs"""
        todo=sorted({p for p in prompts if p not in s.C},key=lambda p:(p[0],len(p[1])))
        for h in dict.fromkeys(p[0] for p in todo):
            Q=[p for p in todo if p[0]==h]
            for a in range(0,len(Q),batch):
                P=Q[a:a+batch]; T=[s.enc(p[1]) for p in P]; k=s.head(h); n=max(map(len,T)); B=len(P); ids=np.full((B,n),151643); mask=np.zeros((B,k+n),int); mask[:,:k]=1; pos=np.zeros((B,n),int)
                for i,t in enumerate(T): u=len(t); ids[i,n-u:]=t; mask[i,k+n-u:]=1; pos[i,n-u:]=np.arange(k,k+u)
                lg=s.fwd(ids,mask,pos,np.zeros(B))[:,-1].astype(np.float64); s.new+=B
                for i,p in enumerate(P): s.C[p]=lg[i,s.L].copy()
        return np.stack([s.C[p] for p in prompts])
