"""Read every message once with the frozen model (Qwen2.5-1.5B-Instruct) and save its last hidden state.
python embed.py SET   SET = bank-practice | bank-scored | clinc   (the kind names go with each)"""
import json, sys, time, numpy as np, torch, pyarrow.parquet as pq
from safetensors.torch import load_file
from transformers import AutoConfig, AutoModelForCausalLM
from transformers.cache_utils import DynamicCache
from tokenizers import Tokenizer
M='/tmp/m/q15'; DATA='/tmp/d'; OUT='/tmp/dop'
SYS={'bank':'You sort messages from customers of a bank. Say in a few words what the customer wants.','clinc':'You sort messages from users of an assistant. Say in a few words what the user wants.'}
def rows(which):
    if which.startswith('bank'):
        R=[json.loads(l) for l in open(f'{DATA}/bank-train.jsonl')]; o=np.random.default_rng(0).permutation(len(R)); o=o[:2000] if which=='bank-practice' else o[2000:7000]
        nm={r['label']:r['label_text'] for r in R}; return [R[i]['text'] for i in o],[R[i]['label'] for i in o],[nm[k].replace('_',' ') for k in range(77)]
    t=pq.read_table(f'{DATA}/clinc-train.parquet'); n=json.loads(t.schema.metadata[b'huggingface'])['info']['features']['intent']['names']; R=[r for r in t.to_pylist() if n[r['intent']]!='oos']
    R=[R[i] for i in np.random.default_rng(0).permutation(len(R))[:4500]]; keep=[k for k in range(len(n)) if n[k]!='oos']; return [r['text'] for r in R],[keep.index(r['intent']) for r in R],[n[k].replace('_',' ') for k in keep]
if __name__=='__main__':
    which=sys.argv[1]; torch.set_num_threads(int(sys.argv[2])); cfg=AutoConfig.from_pretrained(M); m=AutoModelForCausalLM.from_config(cfg,dtype=torch.float32); m.load_state_dict(load_file(M+'/model.safetensors'),strict=False); m.tie_weights(); m=m.model.eval(); tok=Tokenizer.from_file(M+'/tokenizer.json'); e=lambda t: tok.encode(t,add_special_tokens=False).ids
    T,y,names=rows(which); pre=e('<|im_start|>system\n'+SYS[which[:4] if which[:4]=='bank' else 'clinc']+'<|im_end|>\n<|im_start|>user\n')
    with torch.no_grad():
        base=m(torch.tensor([pre]),use_cache=True).past_key_values; kv=[(l.keys,l.values) for l in base.layers]
        def states(T):
            I=[e(t+'<|im_end|>\n<|im_start|>assistant\n') for t in T]; o=sorted(range(len(I)),key=lambda i:len(I[i])); H=np.zeros((len(I),1536),np.float32); t0=time.time()
            for b in range(0,len(o),32):
                j=o[b:b+32]; n=max(len(I[i]) for i in j); n=-(-n//8)*8; B=len(j); ids=torch.zeros(B,n,dtype=torch.long); a=torch.zeros(B,len(pre)+n,dtype=torch.long); a[:,:len(pre)]=1
                for k,i in enumerate(j): ids[k,:len(I[i])]=torch.tensor(I[i]); a[k,len(pre):len(pre)+len(I[i])]=1
                c=DynamicCache()
                for l,(K,V) in enumerate(kv): c.update(K.expand(B,-1,-1,-1),V.expand(B,-1,-1,-1),l)
                x=m(ids,attention_mask=a,past_key_values=c,use_cache=True).last_hidden_state
                for k,i in enumerate(j): H[i]=x[k,len(I[i])-1].numpy()
                if b%320==0: print(b,round(time.time()-t0),flush=True)
            return H
        np.savez(f'{OUT}/{which}.npz',H=states(T),L=states(names),y=y,text=np.array(T),names=np.array(names)); print('saved',which,len(T))
