import json,sys
from places import *
from multiprocessing import Pool
D=load('prac.jsonl'); W,_,_=fit(D,reps=40); hard,easy=halves(D,np.arange(len(D['P'])))
def one(a): pl,c=a; return [ev(D,W,hard,easy,pl,x,10,0) for x in c]
if __name__=='__main__':
    print(len(D['P']),'practice jobs',flush=True); names=[(k,c) for k in GRID for c in GRID[k]]; C=[c for _,c in names]
    with Pool(4) as p: M=np.array(p.map(one,[(pl,C) for pl in places(11,60)],chunksize=1))
    fx=[i for i,(k,_) in enumerate(names) if k=='fixed patience']; Z=100*M/M[:,fx].max(1,keepdims=True); best={}
    for k in GRID:
        ix=[i for i,(q,_) in enumerate(names) if q==k]; b=max(ix,key=lambda i:Z[:,i].mean()); best[k]=[float(x) for x in C[b]]; print(f'{k:22s}{Z[:,b].mean():6.1f} steady {Z[::2,b].mean():6.1f} shifting {Z[1::2,b].mean():6.1f}  trials {len(ix)}',best[k],flush=True)
    json.dump(dict(W=W.tolist(),best=best),open('frozen.json','w'),indent=1)
