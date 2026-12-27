import sys; sys.path.insert(0,'/tmp/w/v2')
from multiprocessing import Pool
from gate_world import run
import numpy as np
cfg=[(a,dict(mire=1.)) for a in("greedy","egreedy","planetes_off")]
with Pool(4) as p: R=p.map(run,[(a,s,o) for a,o in cfg for s in range(60)],chunksize=4)
for i,(a,o) in enumerate(cfg):
    r=R[i*60:i*60+60]; print(a,[(k,round(float(np.mean([x[k] for x in r])),1)) for k in("total","pre","post","collapses","rec")])
