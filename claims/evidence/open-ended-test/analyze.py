"""python3 analyze.py RAW [SWEEP] [OUT] : the rules of RULES.md and CHEMISTRY-RULES.md. 99% t intervals of same-world differences."""
import json, sys
import numpy as np
from scipy.stats import t as T
R = [json.loads(x) for x in open(sys.argv[1])]; AG = list(R[0]["agents"])
def v(a, key="arrive", lo=6, R=R): return 100 * np.array([np.mean(r["agents"][a][key][lo:]) for r in R])   # 5-era blocks; block 6 starts at era 31
def ci(x): return [round(float(x.mean()), 2), round(float(T.ppf(.995, len(x) - 1) * x.std(ddof=1) / len(x) ** .5), 2)]
def d(a, b, **k): m, h = ci(v(a, **k) - v(b, **k)); return dict(diff=m, half=h, low=round(m - h, 2), high=round(m + h, 2))
o = dict(seeds=[R[0]["seed"], R[-1]["seed"], len(R)])
o["D1"] = d("learn", "random"); o["D2"] = d("learn", "plan"); o["D3"] = {b: d("learn", b, lo=9) for b in ("random", "plan")}
o["C1"] = d("chem", "fixed"); o["C2"] = {b: d("chem", b) for b in ("none", "random", "count")}
p = dict(D1=o["D1"]["low"] > 5, D2=o["D2"]["low"] > 5, D3=all(x["low"] > 0 for x in o["D3"].values()), C1=o["C1"]["low"] > 2, C2=all(x["low"] > 0 for x in o["C2"].values()))
o["pass"] = dict(p, DECIDING=p["D1"] and p["D2"] and p["D3"], CHEMISTRY=p["C1"] and p["C2"])
o["room"] = {b: d("oracle", b) for b in ("none", "random", "plan", "learn")}
o["arrival"] = {a: ci(v(a)) for a in AG}; o["whole_era"] = {a: ci(v(a, "era")) for a in AG}
o["learn_minus"] = {b: d("learn", b) for b in ("none", "plain", "count", "ideal")}; o["ideal_minus"] = {b: d("ideal", b) for b in ("none", "random", "plan", "count")}
o["whole_era_learn_minus"] = {b: d("learn", b, key="era") for b in ("none", "random", "plan", "count")}
o["chem_minus_ablation"] = {a: d("chem", a) for a in AG if a.startswith("chem_")}; o["chem_minus_learn"] = d("chem", "learn"); o["chem_minus_plan"] = d("chem", "plan")
o["by_block"] = {a: [round(float(100 * np.mean([r["agents"][a]["arrive"][b] for r in R])), 1) for b in range(12)] for a in AG if "_" not in a}
o["kinds_solved_of_120"] = {a: round(float(np.mean([r["agents"][a]["kinds"] for r in R])), 1) for a in AG if "_" not in a}
o["stray_share"] = {a: dict(zip(("stray_pct_of_budget", "useful", "dull", "noisy"), [round(float(x), 1) for x in (100 * s[:3].sum() / s.sum(), *(100 * s[:3] / max(s[:3].sum(), 1)))])) for a in AG if "_" not in a for s in [np.mean([r["agents"][a]["spent"] for r in R], 0)]}
o["signals"] = dict(zip(("n", "dopamine", "stress", "share", "randomness"), np.mean([r["agents"]["chem"]["signals"] for r in R], 0).round(3).tolist()))
o["dials"] = {}
for k in R[0]["dials"]:
    q = np.array([r["dials"][k] for r in R]); q = np.floor(q) if k == "live" else np.searchsorted(np.quantile(q, (1 / 3, 2 / 3)), q)
    o["dials"][k] = [dict(range=[min(r["dials"][k] for r, z in zip(R, q) if z == c), max(r["dials"][k] for r, z in zip(R, q) if z == c)], **{f"learn-{b}": ci((v("learn") - v(b))[q == c]) for b in ("random", "plan")}, **{"chem-fixed": ci((v("chem") - v("fixed"))[q == c])}) for c in np.unique(q)]
if len(sys.argv) > 2 and sys.argv[2] != "-":
    Q = [json.loads(x) for x in open(sys.argv[2])]; o["score_by_share"] = {a: ci(v(a, R=Q)) for a in Q[0]["agents"]}
if len(sys.argv) > 3: json.dump(o, open(sys.argv[3], "x"), indent=1)
print(json.dumps({k: o[k] for k in o if k not in ("dials",)}, indent=None).replace("}, \"", "},\n \"")); [print(k, *x, sep="\n   ") for k, x in o["dials"].items()]
