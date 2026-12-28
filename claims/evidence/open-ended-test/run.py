"""python3 run.py FIRST LAST OUT [sweep] : every agent on every world, one row per seed. `sweep`: share of budget strayed."""
import json, sys
from multiprocessing import Pool
from world import *
T = json.load(open("tuning.json")); X = json.load(open("chem-tuning.json")); HM = T["home"]
A = {f: (f, T[f]["best"]) for f in ("random", "count", "learn", "plan", "ideal", "oracle")}
A["none"] = ("none", {}); A["plain"] = ("random", json.load(open("plain.json")))
A["fixed"] = ("fixed", X["fixed"]["best"]); c = X["chem"]["best"]; A["chem"] = ("chem", c)
for lab, off in dict(no_dopamine=dict(gd=0), no_stress=dict(gs=0), no_noradrenaline=dict(gn=0), no_serotonin=dict(gp=0), no_links=dict(gx=0), no_slowloop=dict(mu=0)).items(): A["chem_" + lab] = ("chem", dict(c, **off))
B = {f"{f}@{k}": (f, dict(T[f]["best"], kappa=k)) for f in ("random", "learn", "plan") for k in (0, .05, .1, .2, .35, .5, .7, .9)}
def job(a):
    s, L = a; w = make(s); o = {}
    for lab, (f, v) in L.items():
        sc, rd, sp, so, sg = go(w, f, vec(**HM, **v), s)
        o[lab] = dict(arrive=[round(float(x), 5) for x in rd.reshape(-1, 5).mean(1)], era=[round(float(x), 5) for x in sc.reshape(-1, 5).mean(1)], spent=sp.tolist(), kinds=int((so >= .5).sum()))
        if f == "chem": o[lab]["signals"] = [round(float(x), 3) for x in sg / sg[0]]
    return dict(seed=s, dials={k: round(x, 4) for k, x in w["dials"].items()}, agents=o)
if __name__ == "__main__":
    a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; L = B if len(sys.argv) > 4 else A
    go(make(1), "none", vec(), 1)
    with Pool(4) as P, open(out, "x") as f:
        for r in P.imap(job, [(s, L) for s in range(a, b + 1)], 4): f.write(json.dumps(r) + "\n")
