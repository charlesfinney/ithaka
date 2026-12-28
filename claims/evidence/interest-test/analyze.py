"""python3 analyze.py RAW [OUT] : the rules of PLAN.md. Intervals: 99%, same-seed differences, Student t."""
import json, sys
import numpy as np
from scipy.stats import t as T
R = [json.loads(x) for x in open(sys.argv[1])]
S = sorted({r["seed"] for r in R}); D = {(r["world"], r["agent"], r["seed"]): r for r in R}
WN = ["main", "nowarning", "notrivia"]; AG = list(dict.fromkeys(r["agent"] for r in R))
def v(w, a, lab="est", ds=(6, 7, 8)): return np.array([np.mean([D[w, a, s]["score"][f"{lab}|{d}"] for d in ds]) for s in S])
def ci(x): return [round(100 * float(y), 2) for y in (x.mean(), T.ppf(.995, len(x) - 1) * x.std(ddof=1) / len(x) ** .5)]
def d(w, a, b, lab="est"): m, h = ci(v(w, a, lab) - v(w, b, lab)); return dict(diff=m, half=h, low=round(m - h, 2), high=round(m + h, 2))
o = dict(seeds=[S[0], S[-1], len(S)])
o["check1"] = ci(v("main", "none", "truth") - v("main", "none", "truth1"))
o["check2"] = {b: d("main", "oracle", b) for b in ("none", "lp")}
o["R1"] = {b: d("main", "reuse", b) for b in ("lp", "lpc")}
o["R2"] = {b: d("main", "reuse", b) for b in ("bcount", "pcount")}
o["S1_count_vs_lp"] = {b: d("main", "bcount", b) for b in ("lp", "lpc")}
o["R3"] = d("nowarning", "reuse_free", "lp")
o["pass"] = dict(R1=all(x["low"] > 0 for x in o["R1"].values()), R2=all(x["low"] > 0 for x in o["R2"].values()), R3=o["R3"]["low"] > -4)
o["share_solved_6to8"] = {w: {**{a: ci(v(w, a)) for a in AG}, "true_rates": ci(v(w, "none", "truth"))} for w in WN}
o["certified_only"] = {w: {a: ci(v(w, a, "cert")) for a in AG} for w in WN}
o["by_depth_main"] = {a: [ci(v("main", a, ds=(k,)))[0] for k in range(1, 9)] for a in AG}
o["vs_lp"] = {w: {a: d(w, a, "lp") for a in AG if a != "lp"} for w in WN}
def spend(a, w):
    q = [D[w, a, s] for s in S]; st = np.mean([x["info"]["stray"] for x in q]) or 1
    return dict(stray_units=round(st), planning=round(float(np.mean([x["info"]["plan"] for x in q]))), dull_noisy_pct=round(100 * float(np.mean([x["info"]["spent"]["dull"] + x["info"]["spent"]["noisy"] for x in q])) / st, 1), deep_ops=round(float(np.mean([x["deepops"] for x in q])), 2))
o["spending"] = {w: {a: spend(a, w) for a in AG} for w in WN}
o["forecast_rank_corr"] = {w: round(float(np.mean([D[w, "reuse", s]["forecast_rank_corr"] for s in S])), 2) for w in WN}
print(json.dumps(o, indent=1) if len(sys.argv) < 3 else "saved")
if len(sys.argv) > 2: json.dump(o, open(sys.argv[2], "x"), indent=1)
