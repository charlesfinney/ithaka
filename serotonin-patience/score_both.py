"""python score.py JUDGED.jsonl OUT.json   Scores frozen.json on fresh jobs. No setting is chosen here."""
import json,sys
from places_both import *
from multiprocessing import Pool
D=load(sys.argv[1]); F=json.load(open('frozen.json')); W=np.array(F['W']); NAMES=list(F['best']); nf=len(FIX); PL=places(20270,200)
def row(a):
    jobs,k,lives,base=a; hard,easy=halves(D,jobs); r=np.random.default_rng(base+7); tr=np.zeros(KEEP); y=[]
    for i in range(lives): # patience levels of the signal, lived through in another workplace
        o=int(r.integers(len(PL)-1)); o+=o>=k; ev(D,W,hard,easy,PL[o],F['best']['SIGNAL'],1,base+5000+i,trace=tr); y.append(ev(D,W,hard,easy,PL[k],(4,0,0,1,1),1,base+i,yoke=tr.copy()))
    z=[]
    for i in range(lives): # the same control for foresight
        o=int(r.integers(len(PL)-1)); o+=o>=k; ev(D,W,hard,easy,PL[o],F['best']['foresight'],1,base+5000+i,trace=tr); z.append(ev(D,W,hard,easy,PL[k],(4,0,0,1,1),1,base+i,yoke=tr.copy()))
    return [ev(D,W,hard,easy,PL[k],c,lives,base) for c in FIX]+[ev(D,W,hard,easy,PL[k],F['best'][n],lives,base) for n in NAMES]+[np.mean(y),np.mean(z)]
def rep(s):
    r=np.random.default_rng(s); jobs=r.integers(0,len(D['P']),len(D['P'])); M=np.array([row((jobs,int(k),3,s*1000)) for k in r.integers(0,len(PL),80)]); return (100*M[:,nf:]/M[:,:nf].max(1,keepdims=True)).mean(0)
if __name__=='__main__':
    n=len(D['P']); allj=np.arange(n); N=NAMES+['wrong moments','wrong moments of foresight']; REPS=int(sys.argv[3]) if len(sys.argv)>3 else 400
    with Pool(4) as p:
        M=np.array(p.map(row,[(allj,k,10,10**6) for k in range(len(PL))],chunksize=2)); BS=np.array(p.map(rep,range(1,REPS+1),chunksize=4))
    Z=100*M[:,nf:]/M[:,:nf].max(1,keepdims=True); g=N.index('SIGNAL'); out=dict(jobs=n,solved_of_24=np.bincount(D['P'].sum(1),minlength=25).tolist(),levels={},signal_minus={})
    for i,k in enumerate(N): out['levels'][k]=dict(score=round(Z[:,i].mean(),2),steady=round(Z[::2,i].mean(),2),shifting=round(Z[1::2,i].mean(),2),jobs_solved=round(M[:,nf+i].mean(),1)); print(k,out['levels'][k])
    for who,g in (('SIGNAL',N.index('SIGNAL')),('foresight',N.index('foresight'))):
        out[who+' minus']={}
        for i,k in enumerate(N):
            if i!=g: d=BS[:,g]-BS[:,i]; out[who+' minus'][k]=[round(float(x),2) for x in (Z[:,g].mean()-Z[:,i].mean(),*np.quantile(d,[.005,.995]))]; print(who,'minus',k,out[who+' minus'][k])
    del out['signal_minus']; json.dump(out,open(sys.argv[2],'w'),indent=1)
