"""Selection: home settings, then the budget range. Only none, plain random and the oracle run here."""
import numpy as np
from multiprocessing import Pool
from world import *
H=[dict(hwin=a,hlp=b) for a in(4,8,16) for b in(0,1)]
J=[('none',vec(**h)) for h in H]+[('random',vec(kappa=k,**h)) for k in(.05,.2,.5) for h in (H[0],H[2])]+[('oracle',vec(kappa=k,horizon=h,fade=.8,**H[g])) for k in(.05,.2,.5,.8) for h in(4,10) for g in (0,2)]
def job(a):
    s,lo,hi=a; w=make(s,dials=dict(DIALS,units=(lo,hi,1))); return [100*go(w,n,v,s)[0][30:].mean() for n,v in J]
if __name__=="__main__":
    make(1);go(make(1),'none',vec(),1)
    with Pool(4) as P:
        for lo,hi in ((20,80),(40,160),(75,300),(150,600),(40,600)):
            r=np.round(np.mean(P.map(job,[(s,lo,hi) for s in range(1000,1064)]),0),1).tolist(); print(lo,hi,'none',r[:6],'random',r[6:12],'foresight',r[12:],flush=True)
