# pick the harshness of the world from greedy and gate-off only, never from the gate
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from multiprocessing import Pool
from gate_world import run
import numpy as np
S=range(30); cfg=[]
for inc,cap in ((40,160),(60,240),(80,320),(100,400)):
  for m in (15,30,60):
    for a in ("greedy","egreedy","planetes_off"): cfg.append((a,dict(income=inc,cap=cap,mire=m)))
with Pool(4) as p: R=p.map(run,[(a,s,o) for a,o in cfg for s in S],chunksize=4)
for i,(a,o) in enumerate(cfg):
    r=R[i*30:i*30+30]; print(f"{a:13s}{str(o):45s}"+" ".join(f"{k}={np.mean([x[k] for x in r]):6.1f}" for k in("total","pre","post","collapses","failed","rec")),"found=%.2f"%np.mean([x['pre']>30 for x in r]))
