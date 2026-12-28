"""python3 tune.py WORLD FAMILY... : 96 settings per family (192 for checked) on practice seeds 0 to 79. Writes tuning-WORLD-FAMILY.json."""
import itertools, json, os, sys
from multiprocessing import Pool
import numpy as np
from world import *
CTX = json.load(open("context-budget.json"))["units"] if os.path.exists("context-budget.json") else 0
WORLDS = dict(cheap=dict(trial=5), context=dict(G=4, units=CTX), both=dict(G=4, units=CTX, trial=5), price2=dict(trial=2), price10=dict(trial=10), price17=dict())
def grid(**k): return [dict(zip(k, v)) for v in itertools.product(*k.values())]
GRID = dict(
    plain=grid(kappa=(.3, .5, .7, .9), q=(0., .25, .5), window=(10, 30), p0=(.15, .3), s0=(2., 4.)),
    ctx=grid(kappa=(.3, .5, .7, .9), q=(.25, .5), window=(10, 30), m=(1., 2., 4.), p0=(.15, .3)),
    bench=grid(kappa=(.4, .9), cs=(.07, .15, .3, .5), by=("nar", "nar*rate", 2, 4, 6, 10), m=(1., 4.)),
    checked=grid(kappa=(.4, .9), cs=(.07, .15, .3, .5), need=(2, 3, 6), m=(1., 4.)))
GRID1 = dict(GRID, bench=grid(kappa=(.4, .9), cs=(.07, .15, .3, .5), by=("nar", "nar*rate", 2, 4, 6, 10), window=(10, 30)),
             checked=grid(kappa=(.4, .9), cs=(.07, .15, .3, .5), need=(2, 3, 6), window=(10, 30)))   # one situation: m has no meaning
MODES = [(.01, "one"), (.1, "rate"), (.3, "rate"), (.6, "rate")]                 # 48 trained x 4 ways to plan = 192
def job(a):
    base, fam, ov, s = a; m, w, _ = train(s, fam, dict(base, **ov))
    t = {str(i): (certified(m, *x), "plan") for i, x in enumerate(MODES)} if fam == "checked" else {"0": (m.rate, "plan")}
    e = score(w, s, t, (6, 7, 8), 10); return [sum(e[f"{l}|{d}"][0] for d in (6, 7, 8)) / .3 for l in t]
def tune(P, base, fam):
    G = (GRID if base.get("G", 1) > 1 else GRID1)[fam]; v = np.array(P.map(job, [(base, fam, g, s) for g in G for s in range(80)], 8)).reshape(len(G), 80, -1).mean(1)
    i, k = np.unravel_index(int(v.argmax()), v.shape)
    return dict(train=G[i], mode=MODES[k] if fam == "checked" else None, score=round(float(v[i, k]), 2), settings=v.size, all=[[round(float(y), 1) for y in x] for x in v])
if __name__ == "__main__":
    with Pool(4) as P:
        for fam in sys.argv[2:]:
            o = tune(P, WORLDS[sys.argv[1]], fam); json.dump(o, open(f"tuning-{sys.argv[1]}-{fam}.json", "w")); print(sys.argv[1], fam, o["score"], o["settings"], o["train"], o["mode"], flush=True)
