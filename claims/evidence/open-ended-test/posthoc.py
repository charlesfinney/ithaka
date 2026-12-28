"""After the scored run, no verdict. Attack: random straying could stick to recent skills and skip mastered ones;
the learning-driven agent could use those two rules only in its random share. Here it may use them everywhere.
Same for `ideal`. Tuned on practice seeds, compared on fresh seeds 9000-9999. `chem_off` = chemistry agent, all gains zero."""
import json, itertools, random
from multiprocessing import Pool
import numpy as np
from scipy.stats import t as T
from world_posthoc import *
from tune import G, K, R
TU = json.load(open("tuning.json")); X = json.load(open("chem-tuning.json")); HM = TU["home"]
def dr(g, n, s): r = random.Random(s); return [{k: r.choice(x) for k, x in g.items()} for _ in range(n)]
L = dict(learn=dr(G["learn"], 160, 11), ideal=dr(dict(kappa=K, greedy=(0, 1), rest=R, recent=(2, 5, 1e9), skip=(.7, .9, 2)), 60, 12))
def job(a): s, Q = a; w = make(s); return [float(go(w, f, vec(**HM, **v), s)[1][30:].mean()) for f, v in Q]
def ev(P, Q, a, b): return np.array(P.map(job, [(s, Q) for s in range(a, b)], 2))
if __name__ == "__main__":
    go(make(1), "none", vec(), 1)
    with Pool(4) as P:
        o = {}
        for f in L:
            m = ev(P, [(f, v) for v in L[f]], 2000, 2060).mean(0); top = [L[f][i] for i in np.argsort(-m)[:8]]
            m = ev(P, [(f, v) for v in top], 2100, 2300).mean(0); o[f] = top[int(m.argmax())]; print(f, o[f], round(m.max(), 3), flush=True)
        off = dict(X["chem"]["best"], gd=0, gs=0, gn=0, gp=0, gx=0, mu=0)
        Q = dict(learn_plus=("learn", o["learn"]), ideal_plus=("ideal", o["ideal"]), random=("random", TU["random"]["best"]), plan=("plan", TU["plan"]["best"]), chem=("chem", X["chem"]["best"]), chem_off=("chem", off))
        E = 100 * ev(P, list(Q.values()), 9000, 10000); n = list(Q); print(dict(zip(n, E.mean(0).round(2).tolist())))
        for a, b in (("learn_plus", "random"), ("learn_plus", "plan"), ("ideal_plus", "random"), ("ideal_plus", "plan"), ("chem", "chem_off")):
            d = E[:, n.index(a)] - E[:, n.index(b)]; print(f"{a} minus {b}: {d.mean():+.2f} +- {T.ppf(.995, 999) * d.std(ddof=1) / 1000 ** .5:.2f}")
