"""python3 run.py FIRST LAST OUT : every agent in every world, one row per seed and world. Settings come from tuning-*.json."""
import json, sys
from multiprocessing import Pool
import numpy as np
from tune import WORLDS
from world import *
SET = {wn: json.load(open(f"tuning-{wn}.json")) for wn in WORLDS}
KIND = dict(rates="plain", react="plain", all="plain", library="plain", bench="bench", checked="checked", strict="checked", first="checked")

def job(a):
    wn, s = a; tabs = {}; info = {}; done = {}
    def fit(kind, over):
        key = kind + json.dumps(over, sort_keys=True)
        if key not in done: done[key] = train(s, kind, dict(WORLDS[wn], **over))
        return done[key]
    for a, kind in KIND.items():
        c = SET[wn][a]; m, w, inf = fit(kind, c["train"]); info[a] = inf
        name = a if a in ("all", "library") else "checked" if kind == "checked" else "rates"
        tabs[a] = (table(m, name, **c["table"]), "react" if a == "react" else "plan")
        if a in ("checked", "first"):
            tabs[a + "_rates"] = (m.rate, "plan")                      # same trials, certificate ignored
            m2, _, info[a + "_nogap"] = fit(kind, dict(c["train"], gap=False)); tabs[a + "_nogap"] = (table(m2, name, **c["table"]), "plan")
        if a == "rates":
            p = dict(W, **WORLDS[wn])
            for x in ("flat", "raw", "tried", "informed", "truth"): tabs[x] = (table(m, x, w, p), "plan")
            tabs["truth1"] = (tabs["truth"][0], "react")
    p = dict(W, **WORLDS[wn]); e = score(w, p, s, tabs, (6, 7, 8), 40); e.update(score(w, p, s, tabs, (1, 2, 3, 4, 5), 20))
    return dict(world=wn, seed=s, res=e, info=info)

if __name__ == "__main__":
    a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    with Pool(4) as P, open(out, "x") as f:
        for r in P.imap(job, [(wn, s) for s in range(a, b + 1) for wn in WORLDS], 8): f.write(json.dumps(r) + "\n")
