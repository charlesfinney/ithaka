"""Practice seeds only. (1) How much of the room could any check win? (2) A wider search for the checked agent."""
import json, sys
from multiprocessing import Pool
import numpy as np
import world
from world import *
from tune import WORLDS
def tried(m, w, p): B = np.array(w.b); n = np.array([[len(h) for h in row] for row in m.h]); return np.where(n > 0, B, A0 / (A0 + B0))
def sc(m, w, p, s, t): e = score(w, p, s, t, (6, 7, 8), 10); return {l: sum(e[f"{l}|{d}"][0] for d in (6, 7, 8)) / .3 for l in t}
def a1(a):
    wn, s = a; ov = dict(WORLDS[wn], kappa=.5, q=.5); p = dict(W, **ov); m, w, _ = train(s, "plain", ov)
    return sc(m, w, p, s, {"rates": (m.rate, "plan"), "informed": (table(m, "informed", w, p), "plan"), "tried_truth": (tried(m, w, p), "plan"), "truth": (np.array(w.b), "plan")})
G = [dict(kappa=k, cs=c, need=n, q=.5) for k in (.2, .4, .6, .9) for c in (.03, .07, .15, .3, .5, .7) for n in (3, 6, 10)]
def a2(a):
    i, s = a; ov = dict(WORLDS["main"], **G[i]); p = dict(W, **ov); m, w, _ = train(s, "checked", ov); t = {"stop": (table(m, "stop"), "plan"), "rates": (m.rate, "plan")}
    for lam in (.01, .1, .3, .6):
        Z = m.rate * lam; Y = Z.copy()
        for x in m.cert: Z[x] = 1.; Y[x] = m.rate[x]
        t[f"one/{lam}"] = (Z, "plan"); t[f"rate/{lam}"] = (Y, "plan")
    return sc(m, w, p, s, t)
if __name__ == "__main__":
    with Pool(4) as P:
        for wn in WORLDS:
            R = P.map(a1, [(wn, s) for s in range(100, 200)], 4); print(wn, {k: round(np.mean([r[k] for r in R]), 1) for k in R[0]}, flush=True)
        J = [(i, s) for i in range(len(G)) for s in range(80)]; R = P.map(a2, J, 16); o = []
        for l in R[0]:
            v = np.array([r[l] for r in R]).reshape(len(G), 80).mean(1)
            for i in range(len(G)): o.append((round(float(v[i]), 1), l, G[i]))
        for l in R[0]: print(max((x for x in o if x[1] == l), key=lambda x: x[0]))
        json.dump(sorted(o, key=lambda x: -x[0]), open("steel.json", "w"))
