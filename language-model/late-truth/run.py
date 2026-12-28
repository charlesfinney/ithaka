"""python run.py SPLIT N SEED OUT ARM...   ARM = kind:gate[:tag]; kinds none, wait, self, loop, instant, random. Appends one line per case; restarts where it stopped."""
import sys,time,json,os,numpy as np
from engine import Engine; from stream import *
DELAY,SHARE,K=100,.3,2
def main():
    split,N,seed,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; arms=sys.argv[5:]
    R=load(split,'/tmp/d'); opts=sorted({r['PATHOLOGY'] for r in R}); y=[opts.index(r['PATHOLOGY']) for r in R]; S=Sim(R).S; D=[sorted(opts.index(d[0]) for d in r['DIFFERENTIAL_DIAGNOSIS']) for r in R]
    rng=np.random.default_rng(seed); order=[int(q) for q in rng.permutation(len(R))][:N]; told=rng.random(len(order))<SHARE
    E=None; mem={a:{} for a in arms}   # case -> [answer, confirmed]
    done=[json.loads(l) for l in open(out)] if os.path.exists(out) else []; f=open(out,'a')
    for n,q in enumerate(order):
        # late truth: right or wrong about the answer given DELAY cases ago, for a share of cases
        if n>=DELAY and told[n-DELAY]:
            p=order[n-DELAY]
            for a in arms:
                kind=a.split(':')[0]; g=hist[n-DELAY]['a'][a][0]; ok=g==y[p]
                if kind=='wait' and ok: mem[a][p]=[g,True]
                if kind=='loop':
                    if ok: mem[a][p]=[g,True]
                    else: mem[a].pop(p,None)
        if n==0: hist=[]
        ex={}
        for a in arms:
            tag=a.endswith(':tag'); top=sorted(mem[a],key=lambda i:(-S[q,i],i))[:K][::-1]
            ex[a]=(tuple((i,mem[a][i][0],mem[a][i][1] or not tag) for i in top))
        if n<len(done): rec=done[n]; assert rec['q']==q
        else:
            E=E or Engine('/tmp/m/Qwen2.5-1.5B-Instruct-int8-ov',opts,listed=False)
            u=list(dict.fromkeys(ex.values())); res={x:r for part in ([x for x in u if not x],[x for x in u if x]) if part for x,r in zip(part,E.ask([message(R,q,x,opts,True) for x in part],[D[q]]*len(part)))}
            rec={'q':q,'y':y[q],'a':{a:[res[ex[a]][0],round(res[ex[a]][1],4)] for a in arms}}; f.write(json.dumps(rec)+'\n'); f.flush()
        hist.append(rec)
        for a in arms:
            kind,gate=a.split(':')[0],float(a.split(':')[1]) if ':' in a else 0; g,p=rec['a'][a]
            if kind in('self','loop') and p>=gate: mem[a][q]=[g,False]
            if kind=='random': mem[a][q]=[D[q][int(np.random.default_rng([seed,q]).integers(len(D[q])))],False]
            if kind=='instant' and g==y[q]: mem[a][q]=[g,True]
if __name__=='__main__': main()
