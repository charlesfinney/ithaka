"""Selection: only none, plain random and the oracle run here. No learning-driven agent, no planner."""
import sys,json,numpy as np
from multiprocessing import Pool
from world import *
J=dict(none=[('none',vec())],random=[('random',vec(kappa=k,skip=2)) for k in(.3,.6,.9)],oracle=[('oracle',vec(kappa=k,horizon=h,fade=f)) for k in(.6,.9) for h in(4,10) for f in(.9,)])
def job(a):
    s,lo,hi=a; D=dict(DIALS,units=(lo,hi,1)); w=make(s,dials=D)
    return [[go(w,n,v,s)[0][30:].mean() for n,v in L] for L in J.values()]
if __name__=="__main__":
    for lo,hi in ((40,160),(75,300),(150,600),(300,1200),(600,2400)):
        with Pool(4) as P:R=P.map(job,[(s,lo,hi) for s in range(1000,1080)])
        print(lo,hi,{k:np.round(100*np.array([r[i] for r in R]).mean(0),1).tolist() for i,k in enumerate(J)},flush=True)
