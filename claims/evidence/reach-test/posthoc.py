"""After the scored run, no verdict. Main world, scored seeds 6000 to 6799. The tuned agents hold almost no certificates there.
What happens to agents that really certify? Fixed shares, need = 3 successes in a row, certified first, estimates at a gap."""
import json
from multiprocessing import Pool
import numpy as np
from scipy.stats import t as T
from tune import WORLDS
from world import *
SET = json.load(open("tuning-main.json")); CS = (.15, .3, .5)
def job(s):
    ov = dict(WORLDS["main"], **SET["rates"]["train"]); p = dict(W, **ov); m, w, _ = train(s, "plain", ov); t = {"rates": (m.rate, "plan")}; n = {}
    for c in CS:
        m, _, i = train(s, "checked", dict(WORLDS["main"], kappa=.6, q=.5, cs=c, need=3)); n[c] = (i["cert"], i["cert_good"])
        t[f"first {c}"] = (table(m, "checked", lam=.01, val="one"), "plan"); t[f"rates {c}"] = (m.rate, "plan")
    e = score(w, p, s, t, (6, 7, 8), 40); return {l: 100 * sum(e[f"{l}|{d}"][0] for d in (6, 7, 8)) / 120 for l in t}, n
if __name__ == "__main__":
    with Pool(4) as P: R = P.map(job, range(6000, 6800), 8)
    ci = lambda x: f"{x.mean():+.2f} +- {T.ppf(.995, len(x) - 1) * x.std(ddof=1) / len(x) ** .5:.2f}"
    v = {l: np.array([r[0][l] for r in R]) for l in R[0][0]}; print("rates", round(v["rates"].mean(), 2))
    for c in CS:
        q = np.mean([r[1][c] for r in R], 0)
        print(f"share {c}: {q[0]:.1f} certificates, {q[1]:.1f} of them right, of 20 useful tools; certified first minus rates {ci(v[f'first {c}'] - v['rates'])}; minus own trials planned by rates {ci(v[f'first {c}'] - v[f'rates {c}'])}")
