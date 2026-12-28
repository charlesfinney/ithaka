"""Choice of world and measure. Only staying home, random straying (18 settings) and perfect foresight (6) run here."""
import sys,numpy as np
from multiprocessing import Pool
from world import *
H=dict(hwin=6,rest=.02)
J=[('none',vec(**H))]+[('random',vec(kappa=k,recent=r,skip=.8,**H)) for k in(0,.1,.3,.5,.7,.9) for r in(2,5,15)]+[('oracle',vec(kappa=k,horizon=h,fade=.8,**H)) for k in(.2,.5,.8) for h in(4,10)]
def job(a):
    s,lo,hi=a; w=make(s,dials=dict(DIALS,units=(lo,hi,1))); q=[go(w,n,v,s) for n,v in J]; return [[100*x[0][30:].mean() for x in q],[100*x[1][30:].mean() for x in q]]
if __name__=="__main__":
    go(make(1),'none',vec(),1); print("measure: home | best random (setting) | foresight | room")
    with Pool(4) as P:
        for lo,hi in ((40,160),(75,300),(150,600),(300,1200)):
            r=np.mean(P.map(job,[(s,lo,hi) for s in range(1100,1140)]),0)
            for lab,x in zip(("all era","arrival"),r):
                b=x[1:19].argmax(); print(lo,hi,lab,x[0].round(1),x[1+b].round(1),J[1+b][1][:2],x[19:].max().round(1),"room",(x[19:].max()-max(x[0],x[1+b])).round(1),flush=True)
