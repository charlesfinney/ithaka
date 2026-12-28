"""python3 analyze.py RAW [OUT] : the rules of PLAN.md. 99% intervals of same-seed differences (Student t); bootstrap for decay slopes."""
import json, sys
import numpy as np
from scipy.stats import t as T
R = [json.loads(x) for x in open(sys.argv[1])]; D = {(r["world"], r["seed"]): r for r in R}
S = sorted({r["seed"] for r in R}); WN = list(dict.fromkeys(r["world"] for r in R)); AG = list(dict.fromkeys(k.split("|")[0] for k in R[0]["res"]))
N = {d: 40 if d > 5 else 20 for d in range(1, 9)}; DEEP = (6, 7, 8)
def solved(w, a, ds=DEEP): return np.array([100 * sum(D[w, s]["res"][f"{a}|{d}"][0] for d in ds) / sum(N[d] for d in ds) for s in S])
def ci(x): return [round(float(x.mean()), 2), round(float(T.ppf(.995, len(x) - 1) * x.std(ddof=1) / len(x) ** .5), 2)]
def diff(w, a, b, ds=DEEP): m, h = ci(solved(w, a, ds) - solved(w, b, ds)); return dict(diff=m, half=h, low=round(m - h, 2), high=round(m + h, 2))
def slopes(w, a, b, B=4000):
    """Slope of log pooled success against depth 1 to 8, a minus b."""
    x = np.arange(1, 9.) - 4.5; M = [np.stack([solved(w, q, (d,)) for d in range(1, 9)], 1) for q in (a, b)]
    f = lambda i: [float((np.log(m[i].mean(0)) * x).sum() / (x * x).sum()) for m in M]
    g = np.random.default_rng(1); v = np.array([np.subtract(*f(g.integers(0, len(S), len(S)))) for _ in range(B)])
    p = f(np.arange(len(S))); return dict(a=round(p[0], 4), b=round(p[1], 4), diff=round(p[0] - p[1], 4), low=round(float(np.quantile(v, .005)), 4), high=round(float(np.quantile(v, .995)), 4))
def losses(w, a):
    q = np.array([[D[w, s]["res"][f"{a}|{d}"] for d in DEEP] for s in S], float).sum((0, 1)); n = len(S) * sum(N[d] for d in DEEP)
    return dict(solved=round(100 * q[0] / n, 1), lost_to_error=round(100 * (q[3] - q[4]) / n, 1), lost_to_gap=round(100 * (n - q[0] - q[3] + q[4]) / n, 1), error_per_operator=round(100 * q[2] / q[1], 1), rescued=round(100 * q[4] / max(q[3], 1), 1))
RIV = ("all", "library", "rates"); o = dict(seeds=[S[0], S[-1], len(S)], rules={})
for w in WN:
    v = dict(room=diff(w, "truth", "rates"), planning=diff(w, "truth", "truth1"), prize_for_perfect_checks=diff(w, "tried", "rates"))
    for a in ("checked", "first", "strict"):
        v[f"P1 {a}"] = {b: diff(w, a, b) for b in RIV}; v[f"P2 {a}"] = slopes(w, a, "all")
        if a != "strict": v[f"P3 {a}"] = {b: diff(w, a, b) for b in (a + "_rates", "bench")}
    v["pass"] = {k: (v[k]["low"] > 0 if k[1] == "2" else all(x["low"] > 0 for x in v[k].values())) for k in v if k[0] == "P" }
    v["other"] = {f"{a} - {b}": diff(w, a, b) for a, b in (("checked", "flat"), ("checked", "raw"), ("first", "flat"), ("first", "raw"), ("rates", "flat"), ("rates", "raw"), ("informed", "rates"), ("bench", "rates"), ("rates", "library"), ("rates", "react"), ("checked", "checked_nogap"), ("first", "first_nogap"))}
    o["rules"][w] = v
o["solved_6to8"] = {w: {a: ci(solved(w, a)) for a in AG} for w in WN}
o["by_depth_main"] = {a: [ci(solved("main", a, (d,)))[0] for d in range(1, 9)] for a in AG}
o["losses"] = {w: {a: losses(w, a) for a in AG} for w in WN}
o["training"] = {w: {a: {k: round(float(np.mean([D[w, s]["info"][a][k] for s in S])), 1) for k in D[w, S[0]]["info"][a]} for a in D[w, S[0]]["info"]} for w in WN}
if len(sys.argv) > 2: json.dump(o, open(sys.argv[2], "x"), indent=1)
for w in WN:
    print("\n==", w, {k: f"{x['diff']}±{x['half']}" for k, x in o["rules"][w].items() if k in ("room", "planning", "prize_for_perfect_checks")}, o["rules"][w]["pass"])
    for k, x in o["rules"][w].items():
        if k[:2] in ("P1", "P3") or k == "other": print("  ", k, {b: f"{y['diff']}±{y['half']}" for b, y in x.items()})
        if k[:2] == "P2": print("  ", k, x)
    print("  ", {a: x[0] for a, x in o["solved_6to8"][w].items()})
