"""Practice seeds only, after tune.py. `fixed` = the straying agent with a patience setting, 240 settings.
`chem` = the 10 best of those as starting points, with 240 combinations of gains. Same seeds. Writes chem-tuning.json."""
import json, random, itertools
from multiprocessing import Pool
import numpy as np
from world import *
from tune import G as G0
HM = json.load(open("tuning.json"))["home"]
GF = dict(G0["learn"], pat=(1, 3, 8, 16)); GC = dict(gd=(.3, 1, 2), gs=(.3, 1, 2), gn=(.3, 1, 2), gp=(.3, 1, 2), gx=(.5, 1), mu=(0, .5, 2))
def draws(g, n, sd): r = random.Random(sd); return [{k: r.choice(x) for k, x in g.items()} for _ in range(n)]
def job(a): s, f, L = a; w = make(s); return [float(go(w, f, vec(**HM, **v), s)[1][30:].mean()) for v in L]
def stage(P, f, L, a, b): return np.mean(P.map(job, [(s, f, L) for s in range(a, b)], 1), 0)
if __name__ == "__main__":
    go(make(1), "none", vec(), 1); F = draws(GF, 240, 3); out = {}
    with Pool(4) as P:
        o = stage(P, "fixed", F, 2000, 2060); F = [F[i] for i in np.argsort(-o)[:10]]
        C = [dict(F[n % 10], **c) for n, c in enumerate(draws(GC, 240, 4))]
        for c in C: c["kappa"] = max(c["kappa"], .02); c["eps"] = max(c["eps"], .02)      # a signal cannot scale zero
        o = stage(P, "chem", C, 2000, 2060); C = [C[i] for i in np.argsort(-o)[:10]]
        for f, L in (("fixed", F), ("chem", C)):
            t = stage(P, f, L, 2100, 2300); i = np.argsort(-t); out[f] = dict(best=L[i[0]], score=float(t[i[0]]), top=[(round(float(t[j]), 4), L[j]) for j in i]); print(f, *out[f]["top"][:4], sep="\n  ", flush=True)
    json.dump(out, open("chem-tuning.json", "w"), indent=1)
