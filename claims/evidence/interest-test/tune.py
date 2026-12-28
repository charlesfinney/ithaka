"""Practice seeds 0 to 79: 12 settings for every agent that strays. Writes tuning.json."""
import json, sys, itertools
from multiprocessing import Pool
import numpy as np
from world import *
S = range(80)
def grid(rk):
    if rk == "none": return [{}]
    if rk.startswith("reuse"): return [dict(kappa=k, q=q, refresh=a, bsample=b) for k in (.3, .5, .7, .9) for q in (0.,) for a, b in ((10, 10), (10, 20), (20, 10))]
    return [dict(kappa=k, q=q) for k in (.3, .5, .7, .9) for q in (0., .25, .5)]
def job(a):
    rk, i, s = a; ov = grid(rk)[i]; m, w, inf, N = train(s, rk, ov); p = dict(W); p.update(ov)
    e = score(m, w, p, s, (6, 7, 8), 10); return rk, i, np.mean(list(e.values()))
if __name__ == "__main__":
    J = [(rk, i, s) for rk in RANKS for i in range(len(grid(rk))) for s in S]
    with Pool(4) as P: R = P.map(job, J, 16)
    out = {}
    for rk in RANKS:
        v = [np.mean([x[2] for x in R if x[0] == rk and x[1] == i]) for i in range(len(grid(rk)))]
        b = int(np.argmax(v)); out[rk] = dict(best=grid(rk)[b], score=round(float(v[b]), 3), all=[round(float(x), 3) for x in v]); print(rk, out[rk])
    json.dump(out, open("tuning.json", "w"), indent=1)
