# mean of layer-20 states over the message tokens (first token left out) of the frozen Qwen2.5-0.5B. train: 6,000 random messages, test: all 3,080
import json,sys,numpy as np,torch
from transformers import AutoTokenizer, AutoModelForCausalLM
torch.set_num_threads(4); M='m/Qwen2.5-0.5B'
tok=AutoTokenizer.from_pretrained(M); tok.padding_side='right'; mod=AutoModelForCausalLM.from_pretrained(M,dtype=torch.float32).eval()
for split in ['train','test']:
  R=[json.loads(l) for l in open(f'd/bank-{split}.jsonl')]
  idx=np.sort(np.random.default_rng(0).permutation(len(R))[:6000]) if split=='train' else np.arange(len(R))
  idx=sorted(idx,key=lambda i:len(R[i]['text'])); H=[]
  with torch.no_grad():
    for k in range(0,len(idx),32):
      b=tok([R[i]['text'] for i in idx[k:k+32]],return_tensors='pt',padding=True); m=b['attention_mask'][...,None].float().clone(); m[:,0]=0
      h=mod.model(**b,output_hidden_states=True).hidden_states[20]; H.append(((h*m).sum(1)/m.sum(1)).numpy())
      if k%1600==0: print(split,k,flush=True)
  np.savez(f'd/feat-{split}-0.npz',idx=np.array(idx),H=np.concatenate(H))
