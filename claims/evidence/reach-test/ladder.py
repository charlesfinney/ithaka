"""Chooses the world by SELECTION.md. Only the plain success-rate agent and the true rates run here."""
import itertools, json, sys
from multiprocessing import Pool
import numpy as np
from scipy.stats import t as T
from world import *
GRID = [dict(kappa=k, q=q, window=w) for k in (.3, .5, .7, .9) for q in (0., .25, .5) for w in (10, 30)]
LADDER = [30_000, 20_000, 14_000, 10_000, 7_000, 5_000]
def one(a):
    s, ov, n, full = a; p = dict(W, **ov); m, w, inf = train(s, "plain", ov)
    tabs = {"rates": (table(m, "rates"), "plan")}
    if full: tabs.update(truth=(table(m, "truth", w), "plan"), truth1=(table(m, "truth", w), "react"))
    e = score(w, p, s, tabs, (6, 7, 8), n); return {l: 100 * sum(e[f"{l}|{d}"][0] for d in (6, 7, 8)) / (3 * n) for l in tabs}
def ci(x): x = np.array(x); return round(float(x.mean()), 2), round(float(T.ppf(.995, len(x) - 1) * x.std(ddof=1) / len(x) ** .5), 2)
if __name__ == "__main__":
    weak = int(sys.argv[1]); out = []
    with Pool(4) as P:
        for U in LADDER:
            J = [(s, dict(units=U, weak=weak, **g), 10, False) for g in GRID for s in range(80)]
            v = np.array([x["rates"] for x in P.map(one, J, 8)]).reshape(len(GRID), 80).mean(1); g = GRID[int(v.argmax())]
            R = P.map(one, [(s, dict(units=U, weak=weak, **g), 40, True) for s in range(100, 200)], 4)
            f = lambda l: np.array([x[l] for x in R])
            a, b = ci(f("truth") - f("rates")), ci(f("truth") - f("truth1"))
            row = dict(units=U, weak=weak, best=g, tuned=round(float(v.max()), 1), worst=round(float(v.min()), 1), rates=ci(f("rates")), truth=ci(f("truth")), room=a, planning=b, passes=bool(a[0] - a[1] > 10 and b[0] - b[1] > 10))
            print(json.dumps(row), flush=True); out.append(row)
    json.dump(out, open(f"ladder-weak{weak}.json", "x"), indent=1)
