"""Chooses the budget of the context world by SELECTION.md. Only the agents without trials and the true rates run."""
import json
from scipy.stats import t as T
from tune import *
def one(a):
    base, fam, ov, s = a; m, w, _ = train(s, fam, dict(base, **ov)); t = dict(rates=(m.rate, "plan"), tried=(tried(m, w), "plan"), truth=(w.b, "plan"), truth1=(w.b, "step"))
    e = score(w, s, t, (6, 7, 8), 40); return {l: sum(e[f"{l}|{d}"][0] for d in (6, 7, 8)) / 1.2 for l in t}
def ci(x): return [round(float(x.mean()), 2), round(float(T.ppf(.995, len(x) - 1) * x.std(ddof=1) / len(x) ** .5), 2)]
if __name__ == "__main__":
    out = []
    with Pool(4) as P:
        for U in (40000, 28000, 20000, 14000, 10000, 7000, 5000):
            base = dict(G=4, units=U); row = dict(units=U, checks_affordable=80 * 3 * 17 <= U / 2)
            for fam in ("plain", "ctx"):
                o = tune(P, base, fam); R = P.map(one, [(base, fam, o["train"], s) for s in range(100, 200)], 4); f = lambda l: np.array([x[l] for x in R])
                row[fam] = dict(train=o["train"], solved=ci(f("rates")), room=ci(f("truth") - f("rates")), tried_prize=ci(f("tried") - f("rates")))
            row["planning"] = ci(f("truth") - f("truth1")); row["truth"] = ci(f("truth")); lo = lambda x: x[0] - x[1] > 10
            row["passes"] = lo(row["plain"]["room"]) and lo(row["ctx"]["room"]) and lo(row["planning"]); out.append(row); print(json.dumps(row), flush=True)
            if row["passes"]: json.dump(dict(units=U), open("context-budget.json", "w")); break
    json.dump(out, open("ladder.json", "w"), indent=1)
