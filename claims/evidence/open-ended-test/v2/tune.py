"""Practice seeds only. First pass on seeds 2000-2059, best 8 again on 2100-2299. Writes tuning.json."""
import json, random, itertools
from multiprocessing import Pool
import numpy as np
from world import *
K = (0, .05, .1, .2, .35, .5, .7); R = (.02, .1, .3)
G = dict(random=dict(kappa=K, recent=(2, 5, 15, 1e9), skip=(.7, .9, 2), rest=R),
 count=dict(kappa=K, skip=(.6, .7, .8, .9, 2), rest=R),
 learn=dict(kappa=K, signal=(0, 1, 2), window=(8, 16, 32), eps=(0, .1, .3), first=(2, 4, 8), greedy=(0, 1), recent=(2, 5, 1e9), skip=(.7, .9, 2), rest=R),
 plan=dict(kappa=K, fade=(.5, .8, .95), child=(0, .2, .5, 1), uselp=(0, 1), eps=(0, .05, .2), recent=(2, 5, 1e9), skip=(.7, .9, 2), rest=R),
 ideal=dict(kappa=K, greedy=(0, 1), rest=R), oracle=dict(kappa=K, fade=(.5, .8, .95), horizon=(4, 10), rest=R))
N = dict(learn=120)
HOME = [dict(hwin=a, hlp=b) for a in (4, 6, 8, 12, 16) for b in (0, 1)]
def grid(f):
    a = [dict(zip(G[f], c)) for c in itertools.product(*G[f].values())]; random.Random(1).shuffle(a); return a[:N.get(f, 60)]
def home(s): w = make(s); return [go(w, "none", vec(**h), s)[0][30:].mean() for h in HOME]
def job(a):
    s, IX, h = a; w = make(s); return {f: [float(go(w, f, vec(**h, **grid(f)[i]), s)[0][30:].mean()) for i in ix] for f, ix in IX.items()}
if __name__ == "__main__":
    go(make(1), "none", vec(), 1)
    with Pool(4) as P:
        hs = np.mean(P.map(home, range(2000, 2200)), 0); h = HOME[int(hs.argmax())]; print("home", h, hs.round(3))
        def stage(IX, a, b):
            r = P.map(job, [(s, IX, h) for s in range(a, b)], 1); return {f: np.mean([x[f] for x in r], 0) for f in IX}
        one = stage({f: list(range(len(grid(f)))) for f in G}, 2000, 2060); IX = {f: np.argsort(-one[f])[:8].tolist() for f in G}
        two = stage(IX, 2100, 2300); out = dict(home=h)
        for f in G:
            o = np.argsort(-two[f]); out[f] = dict(best=grid(f)[IX[f][o[0]]], score=float(two[f][o[0]]), top=[(round(float(two[f][j]), 3), grid(f)[IX[f][j]]) for j in o], first=[(round(float(one[f][i]), 3), grid(f)[i]) for i in range(len(grid(f)))])
            print(f, *out[f]["top"][:3], sep="\n  ")
    json.dump(out, open("tuning.json", "w"), indent=1)
