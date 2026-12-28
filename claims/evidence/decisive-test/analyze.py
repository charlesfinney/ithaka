"""python3 analyze.py RAW [OUT] : the rules of RULES.md. 99.67% t intervals of same-seed differences."""
import json, sys
import numpy as np
from scipy.stats import t as T
R = [json.loads(x) for x in open(sys.argv[1])]; D = {(r["world"], r["seed"]): r for r in R}; S = sorted({r["seed"] for r in R})
WN = list(dict.fromkeys(r["world"] for r in R)); LV = 1 - .01 / 6
def solved(w, a, ds=(6, 7, 8)): return np.array([100 * sum(D[w, s]["res"][f"{a}|{d}"][0] for d in ds) / sum(40 if d > 5 else 10 for d in ds) for s in S])
def ci(x): return [round(float(x.mean()), 2), round(float(T.ppf(LV, len(x) - 1) * x.std(ddof=1) / len(x) ** .5), 2)]
def d(w, a, b): m, h = ci(solved(w, a) - solved(w, b)); return dict(diff=m, half=h, low=round(m - h, 2), high=round(m + h, 2))
o = dict(seeds=[S[0], S[-1], len(S)], worlds={})
for w in WN:
    AG = list(dict.fromkeys(k.split("|")[0] for k in D[w, S[0]]["res"])); un = ["plain"] + ["ctx"] * ("ctx" in AG)
    sc = {f: json.load(open(f"tuning-{w}-{f}.json"))["score"] for f in ("bench", "checked")}; ts = max(sc, key=sc.get)
    v = dict(testing_system=ts, R1={u: d(w, ts, u) for u in un}, R2={x: d(w, "checked", x) for x in ("plain", "bench", "checked_rates")})
    v["pass"] = dict(R1=all(x["low"] > 0 for x in v["R1"].values()), R2=v["R2"]["plain"]["low"] > 0 and all(v["R2"][x]["low"] > 1 for x in ("bench", "checked_rates")))
    v["other"] = {f"{a} - {b}": d(w, a, b) for a, b in [("truth", u) for u in un] + [(u + "_tried", u) for u in un] + [("truth", "truth1"), ("bench", "plain"), ("checked", "plain")] + ([("ctx", "plain"), ("bench", "ctx"), ("checked", "ctx")] if "ctx" in AG else [])}
    v["solved"] = {a: ci(solved(w, a))[0] for a in AG}; v["by_depth"] = {a: [round(float(solved(w, a, (k,)).mean()), 1) for k in range(1, 9)] for a in AG}
    v["error_per_tool"] = {a: round(100 * sum(D[w, s]["res"][f"{a}|{k}"][2] for s in S for k in (6, 7, 8)) / sum(D[w, s]["res"][f"{a}|{k}"][1] for s in S for k in (6, 7, 8)), 1) for a in AG}
    v["training"] = {f: {k: round(float(np.mean([D[w, s]["info"][f][k] for s in S])), 1) for k in ("strays", "trials", "bench", "units", "cert", "cert_good", "need_cells")} for f in D[w, S[0]]["info"]}
    o["worlds"][w] = v
    print("\n==", w, "testing system:", ts, v["pass"])
    for k in ("R1", "R2", "other"): print("  ", k, {b: f"{x['diff']}±{x['half']}" for b, x in v[k].items()})
    print("  ", v["solved"], "\n  ", {f: (x["trials"], x["cert"], x["cert_good"], x["need_cells"]) for f, x in v["training"].items()})
if len(sys.argv) > 2: json.dump(o, open(sys.argv[2], "x"), indent=1)
