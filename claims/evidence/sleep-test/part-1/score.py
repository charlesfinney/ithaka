"""The scored run. python score.py SET BUDGET STREAM  -> raw/SET-STREAM-BUDGET.npz. 40 orders (seeds 9000-9039), every arm on the same orders, settings from practice."""
import os
from replay import *
SEEDS=40
if __name__=='__main__':
    which,stream,budget=sys.argv[1],sys.argv[2],float(sys.argv[3]); best={}
    for l in open('tuning/part1.jsonl'): r=json.loads(l); best[(r['arm'] if r['model'] else r['arm']+'-nomodel',r['stream'],r['budget'])]=r['best']
    S={True:Set(which),False:Set(which,False)}; out={}; arms=[a for a in dict.fromkeys(k[0] for k in best) if a!='linucb']+(['linucb'] if budget==1 else [])
    for a in arms:
        p=best.get((a,stream,budget)) or best.get((a,stream,1.)); 
        if p is None: continue
        s=S['nomodel' not in a]; n=len(s.y); h=np.full((SEEDS,n),-1,np.int8); on=np.zeros(SEEDS); K=10 if a=='linucb' else SEEDS
        for k in range(K): x=play(s,a.replace('-nomodel',''),9000+k,stream,p,budget); on[k]=x[0]; h[k,x[3][2]]=x[3][3]
        out[a]=h[:K]; out[a+'|online']=on[:K]; print(which,stream,budget,a,'held out',round(float(h[h>=0].mean()),4),'online',round(float(on[:K].mean()),4),flush=True)
    os.makedirs('raw',exist_ok=True); np.savez_compressed(f'raw/{which}-{stream}-{int(budget)}.npz',**out)
