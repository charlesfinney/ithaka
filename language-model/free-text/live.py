"""Learners that write text and hear only right or wrong, one question at a time.
Weights: each change = rate x signal x gradient of the mean log-probability of the answer written. Awake: one change for the new answer.
Asleep: one more change for `replay` random old answers, each with its old result and a signal worked out afresh.
signal: dopamine = result - expectation, the model's own present probability of that answer (expect: seq = whole answer, mean = per token);
average = result - running average; reward = result.
Examples (the engineering rival): weights stay fixed. Its own confirmed-right answers to the k most similar questions go into the prompt.
hint: a person's advice on how to write names and values is added to the instruction."""
import sys,json,time,math,os; from task import *; from engine import *
HINT='You write SQLite queries. Always put column names in double quotes and text values in single quotes. Use only table t. Answer with one query and nothing else.'
def embed(C,kind):
    if kind=='bge':
        from transformers import AutoModel,AutoTokenizer
        t=AutoTokenizer.from_pretrained('/tmp/m/bge'); m=AutoModel.from_pretrained('/tmp/m/bge').eval(); out=[]
        with torch.no_grad():
            for i in range(0,len(C),32): out.append(F.normalize(m(**t([r['question'] for r in C[i:i+32]],return_tensors='pt',padding=True)).last_hidden_state[:,0].float(),dim=1))
        return torch.cat(out).numpy()
    words=[re.findall(r'\w+',r['question'].lower()) for r in C]; v={w:i for i,w in enumerate(sorted({a for w in words for a in w}))}; X=np.zeros((len(C),len(v)))
    for i,w in enumerate(words):
        for a in w: X[i,v[a]]+=1
    X*=np.log(len(C)/(X>0).sum(0)); return X/np.linalg.norm(X,axis=1,keepdims=True)
class Learner:
    def __init__(s,k,C,emb):
        s.k=k; s.C=C; s.rng=np.random.default_rng(1000+k.get('order',0)); s.order=np.random.default_rng(k.get('order',0)).permutation(len(C))[:k.get('n')]; s.old=[]; s.mean=.4; s.log=[]
        s.emb=emb; s.mem=[]; s.learns=k['signal'] not in ('frozen','examples'); s.top=fresh() if s.learns else BASE; s.par=[w[n].requires_grad_(True) for w in s.top for n in P] if s.learns else []
    def prompt(s,i):
        r=s.C[i]; say=lambda p: enc(p.replace(SYSTEM,HINT) if s.k.get('hint') else p)
        if s.k['signal']!='examples' or not s.mem: return say(prompt(r))
        X=s.emb[s.k['by']]; m=np.array([a for a,_ in s.mem]); near=np.argsort(-(X[m]@X[i]),kind='stable')[:s.k['shots']][::-1]; return say(prompt(r,[(ask(s.C[s.mem[j][0]]),s.mem[j][1]) for j in near]))
    def change(s,batch):
        l,n=logp(s.top,[(h,a) for h,a,_ in batch]); r=torch.tensor([float(x[2]) for x in batch]); tot=l.sum(1); per=tot/n; e=(tot if s.k.get('expect','seq')=='seq' else per).detach().exp()
        d={'dopamine':r-e,'average':r-s.mean,'reward':r}[s.k['signal']]
        if float(d.abs().max())>0:
            (per*d).sum().backward()
            with torch.no_grad():
                for w in s.par: w.add_(w.grad,alpha=s.k['rate']); w.grad=None
        return float(e[0])
    def hear(s,i,a,h):
        text=dec(a[:-1] if a[-1]==END else a); r=right(s.C[i],text) if a[-1]==END else 0; e=-1.
        if s.learns:
            e=s.change([(h,a,r)]); s.mean+=.02*(r-s.mean); s.old.append((h,a,r)); m=s.k.get('replay',0)
            if m: s.change([s.old[j] for j in s.rng.integers(0,len(s.old),m)])
        elif r and s.k['signal']=='examples': s.mem.append((i,clean(text)))
        s.log.append((int(i),r,round(e,4),len(a),text))
bucket=lambda n: 0 if n<256 else 1 if n<640 else 2 if n<1280 else 3
def go(C,K,name=None,every=50):
    emb={b:embed(C,b) for b in {k['by'] for k in K if 'by' in k}}; L=[Learner(k,C,emb) for k in K]; t=time.time(); n=len(L[0].order)
    for s in range(n):
        p=[l.prompt(l.order[s]) for l in L]; got={}
        for g in {bucket(len(x)) for x in p}:   # prompts of similar length run together
            I=[i for i,x in enumerate(p) if bucket(len(x))==g]; J=[L[i] for i in I]; o,H=write([p[i] for i in I],[l.top for l in J],[l.k.get('temp',0) for l in J],[l.rng for l in J]); got.update(zip(I,zip(o,H)))
        for i,l in enumerate(L): l.hear(l.order[s],*got[i])
        if s%every==every-1 or s==n-1:
            print(s+1,round((time.time()-t)/(s+1),1),'s/step',[round(float(np.mean([x[1] for x in l.log])),3) for l in L],flush=True)
            if name: json.dump([{'k':l.k,'log':l.log} for l in L],open(name,'w'))
    for l in L: r=[x[1] for x in l.log]; print(json.dumps(l.k),'| after100',round(float(np.mean(r[100:])),3),'quarters',[round(float(np.mean(x)),3) for x in np.array_split(r,4)],flush=True)
BASE=fresh(BF)
if __name__=='__main__':   # practice: python live.py JOB.json OUT.json
    torch.set_num_threads(int(os.environ.get('T','4'))); go(cases('validation',300),json.load(open(sys.argv[1])),sys.argv[2])
