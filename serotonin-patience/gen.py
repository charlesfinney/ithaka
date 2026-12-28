"""Many independent tries per job. python gen.py MODEL SPLITS TRIES SEED OUT"""
import openvino_genai as g,time,json,sys,os
m,splits,R,seed,out=sys.argv[1],sys.argv[2].split(','),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
D=json.load(open('mbpp.json')); d=[r for s in splits for r in D[s]]
done={json.loads(l)['id'] for l in open(out)} if os.path.exists(out) else set()
sc=g.SchedulerConfig(); sc.cache_size=3; sc.max_num_seqs=64; sc.enable_prefix_caching=True
p=g.LLMPipeline(m,'CPU',scheduler_config=sc); t=p.get_tokenizer()
def pr(r): return t.apply_chat_template([{'role':'user','content':f"{r['text']}\nYour code should pass this test:\n{r['tests'][0]}\nReply with only the Python code."}],add_generation_prompt=True)
f=open(out,'a')
for r in d:
    if r['id'] in done: continue
    q=pr(r); c=g.GenerationConfig(max_new_tokens=256,do_sample=True,temperature=0.8,top_p=0.95,num_return_sequences=R,logprobs=0,rng_seed=seed*100003+r['id']); c.apply_chat_template=False
    s=time.time(); o=p.generate([q],c)
    f.write(json.dumps(dict(id=r['id'],read=int(t.encode(q).input_ids.shape[1]),score=[float(x) for x in o.scores],tok=[int(t.encode(x).input_ids.shape[1])+1 for x in o.texts],text=list(o.texts),sec=round(time.time()-s,1)))+'\n'); f.flush()
