"""python3 run.py FIRST LAST OUT : every agent, every world, one row per seed. Settings come from tuning.json."""
import json, sys
from multiprocessing import Pool
import numpy as np
from world import *
WORLDS = dict(main={}, nowarning=dict(swap=True), notrivia=dict(trivia=False))
SET = {k: v["best"] for k, v in json.load(open("tuning.json")).items()}
SET["reuse_unbilled"] = dict(SET["reuse"], bill=0)      # diagnosis only: forecast planning costs nothing
def job(a):
    wn, name, s = a; ov = dict(WORLDS[wn], **SET[name]); rk = "reuse" if name == "reuse_unbilled" else name; p = dict(W); p.update(ov)
    m, w, inf, N = train(s, rk, ov)
    ex = [("cert", certified(m), "plan")]
    if rk == "none": B = np.array(w.b); ex += [("truth", B, "plan"), ("truth1", B, "react")]
    row = dict(world=wn, agent=name, seed=s, score=score(m, w, p, s, n=40, extra=ex), info=inf)
    B = np.array(w.b); deep = w.deep1                      # deep operators known: true rate above .9 and believed above .8
    row["deepops"] = int(((B[deep] > .9) & (m.rate[deep] > .8)).sum())
    if rk == "reuse":                                      # does the forecast predict what later plans use?
        q = random.Random(f"{s}-use"); f = [Task(q, w, p, 6 + n % 3, w.b, w.deep1) for n in range(60)]
        U, _ = uses(f, [B] * 60, w.C); a, b = N.ravel(), U.ravel(); k = (a > 0) | (b > 0)
        ra, rb = a[k].argsort().argsort(), b[k].argsort().argsort(); row["forecast_rank_corr"] = float(np.corrcoef(ra, rb)[0, 1])
    return row
if __name__ == "__main__":
    a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    J = [(wn, rk, s) for s in range(a, b + 1) for wn in WORLDS for rk in RANKS + ["reuse_unbilled"]]
    with Pool(4) as P, open(out, "x") as f:
        for r in P.imap(job, J, 8): f.write(json.dumps(r) + "\n")
