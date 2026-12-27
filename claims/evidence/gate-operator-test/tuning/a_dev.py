# tune each stopping rule with the same number of settings, practice seeds 0-59 only
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from multiprocessing import Pool
from gate_world import run
import numpy as np
import sys
W=dict(old=True) if 'old' in sys.argv else {}
S=range(60)
cfg=[("greedy",{}),("egreedy",{}),("planetes_off",{}),("planetes_mean",{})]+[("planetes_gate",dict(delta=d)) for d in (.005,.01,.02,.05,.1,.2)]+[("planetes_light",dict(x=x)) for x in (.15,.3,.45,.6,.75,.9)]+[("egreedy_light",dict(x=x)) for x in (.15,.3,.45,.6,.75,.9)]
with Pool(4) as p: R=p.map(run,[(a,s,dict(o,**W)) for a,o in cfg for s in S],chunksize=4)
off=[x["total"] for x in R[120:180]]
for i,(a,o) in enumerate(cfg):
    r=R[i*60:i*60+60]; d=np.array([x["total"] for x in r])-off
    print(f"{a:15s}{str(o):15s}"+" ".join(f"{k}={np.mean([x[k] for x in r]):7.1f}" for k in("total","pre","post","collapses","failed","launched","stops","stray_steps","rec")),"vs off %.1f±%.1f"%(d.mean(),2*d.std(ddof=1)/60**.5))
