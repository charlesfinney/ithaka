"""python3 tune.py WORLD... : settings chosen on practice seeds 0 to 79. Writes tuning-WORLD.json.
24 settings for rates, react and bench, 48 for all and library, 648 for the checked agent (a deliberate head start)."""
import json, sys
from multiprocessing import Pool
import numpy as np
from world import *
WORLDS = dict(main=dict(units=5000), u30=dict(units=30000), u14=dict(units=14000), u7=dict(units=7000),
              weak4=dict(units=5000, weak=4), trivia=dict(units=5000, trivia=True), spare=dict(units=5000, spare=1), cheap=dict(units=5000, trial=5))
PLAIN = [dict(kappa=k, q=q, window=w) for k in (.3, .5, .7, .9) for q in (0., .25, .5) for w in (10, 30)]
CHECK = [dict(kappa=k, cs=c, need=n, q=.5) for k in (.2, .4, .6, .9) for c in (.03, .07, .15, .3, .5, .7) for n in (3, 6, 10)]
BENCH = [dict(kappa=k, cs=c, by=b, window=w, q=.5) for k in (.3, .6) for c in (.07, .15, .3) for b in ("nar", "nar*rate") for w in (10, 30)]
GRID = dict(plain=PLAIN, checked=CHECK, bench=BENCH)
MODES = [dict(lam=0.)] + [dict(lam=l, val=v) for l in (.01, .1, .3, .6) for v in ("one", "rate")]
def job(a):
    wn, kind, i, s = a; ov = dict(WORLDS[wn], **GRID[kind][i]); p = dict(W, **ov); m, w, _ = train(s, kind, ov); t = {}
    if kind == "plain":
        t = {("rates", 0): (m.rate, "plan"), ("react", 0): (m.rate, "react")}
        t.update({("all", x): (table(m, "all", **MODES[x]), "plan") for x in (0, 1)})
        if ov["q"] == .5 and ov["window"] == 10:
            t.update({("library", (n, x)): (table(m, "library", size=n, **MODES[x]), "plan") for n in (10, 15, 20, 30, 40, 60) for x in (0, 1)})
    elif kind == "checked": t = {("checked", x): (table(m, "checked", **MODES[x]), "plan") for x in range(9)}
    else: t = {("bench", 0): (m.rate, "plan")}
    e = score(w, p, s, t, (6, 7, 8), 10); return {l: sum(e[f"{l}|{d}"][0] for d in (6, 7, 8)) / .3 for l in t}
if __name__ == "__main__":
    for wn in sys.argv[1:]:
        J = [(wn, k, i, s) for k in GRID for i in range(len(GRID[k])) for s in range(80)]
        with Pool(4) as P: R = P.map(job, J, 16)
        acc = {}; fam = {}
        for (_, k, i, s), r in zip(J, R):
            for l, v in r.items(): acc.setdefault((k, i, l), []).append(v)
        for (k, i, (a, x)), v in acc.items():
            tab = dict(size=x[0], **MODES[x[1]]) if a == "library" else MODES[x] if a in ("all", "checked") else {}
            fam.setdefault(a, []).append((float(np.mean(v)), dict(train=GRID[k][i], table=tab)))
        fam["strict"] = [x for x in fam["checked"] if x[1]["table"] == MODES[0]]        # certified only, stops at a gap
        fam["first"] = [x for x in fam["checked"] if x[1]["table"] == MODES[1]]         # certified first, estimates only at a gap
        out = {a: dict(max(v, key=lambda x: x[0])[1], score=round(max(x[0] for x in v), 1), settings=len(v)) for a, v in fam.items()}
        json.dump(out, open(f"tuning-{wn}.json", "w"), indent=1); print(wn, *out.items(), sep="\n  ", flush=True)
