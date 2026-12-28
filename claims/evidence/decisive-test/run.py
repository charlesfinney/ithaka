"""python3 run.py FIRST LAST OUT [WORLD...] : one row per seed and world. Settings come from tuning-*.json."""
import json, sys
from tune import *
def job(a):
    wn, s = a; base = WORLDS[wn]; tabs = {}; info = {}
    for fam in ("plain", "ctx", "bench", "checked"):
        if fam == "ctx" and base.get("G", 1) == 1: continue
        c = json.load(open(f"tuning-{wn}-{fam}.json")); m, w, info[fam] = train(s, fam, dict(base, **c["train"]))
        if fam == "checked": tabs["checked"] = (certified(m, *c["mode"]), "plan"); tabs["checked_rates"] = (m.rate, "plan")
        else: tabs[fam] = (m.rate, "plan"); tabs[fam + "_tried"] = (tried(m, w), "plan")
    tabs["truth"] = (w.b, "plan"); tabs["truth1"] = (w.b, "step")
    e = score(w, s, tabs, (6, 7, 8), 40); e.update(score(w, s, tabs, (1, 2, 3, 4, 5), 10)); return dict(world=wn, seed=s, res=e, info=info)
if __name__ == "__main__":
    a, b = int(sys.argv[1]), int(sys.argv[2]); ws = sys.argv[4:] or list(WORLDS)
    with Pool(4) as P, open(sys.argv[3], "x") as f:
        for r in P.imap(job, [(wn, s) for s in range(a, b + 1) for wn in ws], 4): f.write(json.dumps(r) + "\n")
