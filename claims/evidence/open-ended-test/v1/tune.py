"""Practice seeds only. 60 settings per family on seeds 2000-2079, best 8 again on 2100-2299. Writes tuning.json."""
import json, random, itertools, sys
from multiprocessing import Pool
import numpy as np
from world import *
K = (.05, .1, .2, .3, .5, .7, .9)
G = dict(random=dict(kappa=K, recent=(2, 5, 15, 1e9), skip=(.7, .9, 2)),
 count=dict(kappa=K, skip=(.6, .7, .8, .9, 2), window=(8, 16, 32)),
 learn=dict(kappa=K, signal=(0, 1, 2), window=(8, 16, 32), eps=(0, .1, .3), first=(2, 4, 8), greedy=(0, 1), recent=(5, 1e9), skip=(.9, 2)),
 plan=dict(kappa=K, window=(8, 16, 32), fade=(.5, .8, .95), child=(0, .2, .5, 1), uselp=(0, 1), rest=(0, .05, .2), recent=(5, 1e9), skip=(.7, .9)))
def grid(f):
    a = [dict(zip(G[f], c)) for c in itertools.product(*G[f].values())]; random.Random(1).shuffle(a); return a[:60]
def job(s):
    w = make(s); return {f: [float(go(w, f, vec(**grid(f)[i]), s)[0][30:].mean()) for i in ix] for f, ix in IX.items()}
IX = {f: range(60) for f in G}
def stage(a, b):
    with Pool(4) as P: R = P.map(job, range(a, b), 2)
    return {f: np.mean([r[f] for r in R], 0) for f in IX}
if __name__ == "__main__":
    one = stage(2000, 2080); IX = {f: np.argsort(-one[f])[:8].tolist() for f in G}
    two = stage(2100, 2300); out = {}
    for f in G:
        o = np.argsort(-two[f]); out[f] = dict(best=grid(f)[IX[f][o[0]]], score=float(two[f][o[0]]), top=[(round(float(two[f][j]), 3), grid(f)[IX[f][j]]) for j in o], first=[(round(float(one[f][i]), 3), grid(f)[i]) for i in range(60)])
        print(f, *out[f]["top"][:4], sep="\n  ")
    json.dump(out, open("tuning.json", "w"), indent=1)
