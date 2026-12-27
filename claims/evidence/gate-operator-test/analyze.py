"""Applies the rules in PLAN.md. Usage: python analyze.py RAWDIR OUTDIR"""
import csv, glob, json, math, random, sys
import numpy as np
raw, out = sys.argv[1], sys.argv[2]
def load(p): return [json.loads(l) for f in sorted(glob.glob(f"{raw}/{p}-[0-9]*.jsonl")) for l in open(f)]
def ci(d, z):
    d = np.asarray(d, float); return d.mean(), z * d.std(ddof=1) / math.sqrt(len(d))
Z95, Z99 = 1.972, 2.601          # Student t, 199 degrees of freedom
res = {"primary": {}, "gate": {}, "ops": {}, "slopes": {}, "budget": {}}
def test(name, d, up=True):
    m, h = ci(d, Z99); ok = (m - h > 0) if up else (m + h < 0)
    res["primary"][name] = dict(mean=m, ci99=h, ci95=ci(d, Z95)[1], n=len(d), passed=bool(ok)); return ok

G = {}
for r in load("gate"): G.setdefault((r["world"], r["agent"]), {})[r["seed"]] = r
def col(w, a, k): return np.array([G[w, a][s][k] for s in sorted(G[w, a])], float)
for (w, a) in G:
    res["gate"][f"{w}|{a}"] = {k: ci(col(w, a, k), Z95) for k in ("total", "pre", "post", "collapses", "failed", "stray_steps", "rec")}
def diff(w, a, b, k): return col(w, a, k) - col(w, b, k)
g = "planetes_gate"
g1 = test("G1a gate vs no gate, reward", diff("harsh", g, "planetes_off", "total"))
g1 &= test("G1b gate vs no gate, collapses", diff("harsh", g, "planetes_off", "collapses"), up=False)
g2 = test("G2 gate vs fuel light, reward", diff("harsh", g, "planetes_light", "total"))
s1 = test("S1 gated Planetes vs greedy, reward", diff("harsh", g, "greedy", "total"))
res["gate_pairs95"] = {f"{w}|gate - {b}|{k}": ci(diff(w, g, b, k), Z95) for w in dict.fromkeys(x[0] for x in G)
                       for b in ("planetes_off", "planetes_light", "planetes_mean", "greedy", "egreedy") for k in ("total", "collapses", "rec")}

O = sorted(load("ops"), key=lambda r: r["seed"])
arms = list(dict.fromkeys(k.split("|")[1] for k in O[0]["res"]))
def suc(draw, a, kind, xs, rows=O): return np.array([np.mean([r["res"][f"{draw}|{a}|{kind}|{x}"][0] for x in xs]) for r in rows])
deep = (6, 7, 8)
for dr in ("same", "flat"):
    for a in arms:
        e = {f"d{x}": suc(dr, a, "depth", [x]).mean() for x in range(1, 9)}
        e |= {f"w{x}": suc(dr, a, "width", [x]).mean() for x in range(1, 6)}
        e["deep"] = ci(suc(dr, a, "depth", deep), Z95)
        v = np.array([[r["res"][f"{dr}|{a}|depth|{x}"][1:] for x in range(1, 9)] for r in O]).sum((0, 1))
        e["error_per_operator"] = v[1] / v[0]; e["recovered_after_error"] = v[3] / max(1, v[2])
        res["ops"][f"{dr}|{a}"] = e
def slope(a, idx, dr="same"):
    p = np.array([[r["res"][f"{dr}|{a}|depth|{x}"][0] for x in range(1, 9)] for r in O])[idx].mean(0)
    return np.polyfit(range(1, 9), np.log(np.maximum(p, .5 / (10 * len(idx)))), 1)[0]
rs = np.random.RandomState(1); n = len(O); boot = [rs.randint(0, n, n) for _ in range(4000)]
for a in arms:
    b = [slope(a, i) for i in boot]; res["slopes"][a] = [slope(a, np.arange(n)), *np.percentile(b, [2.5, 97.5])]
c = suc("same", "certified", "depth", deep)
o1 = True
for b in ("all", "library"): o1 &= test(f"O1 certified vs {b}, depth 6-8", c - suc("same", b, "depth", deep))
sd = np.percentile([slope("certified", i) - slope("all", i) for i in boot], [.5, 99.5])
res["primary"]["O1 decay slope, certified minus all"] = dict(ci99=list(sd), passed=bool(sd[0] > 0)); o1 &= sd[0] > 0
o2 = True
for b in ("estimate", "react", "ownmap"): o2 &= test(f"O2 certified vs {b}, depth 6-8", c - suc("same", b, "depth", deep))
f = suc("flat", "avail", "depth", deep)
c1 = test("C1 penalty vs plain Planetes, depth 6-8", f - suc("flat", "certified", "depth", deep))
c2 = test("C2 penalty vs count bonus, depth 6-8", f - suc("flat", "count", "depth", deep))
res["info"] = {k: {m: ci([r["info"][k][m] for r in O], Z95) for m in O[0]["info"][k]} for k in O[0]["info"]}
res["ops_pairs95"] = {f"{dr}|{a} - {b}": ci(suc(dr, a, "depth", deep) - suc(dr, b, "depth", deep), Z95) for dr in ("same", "flat")
                      for a, b in (("cert+estimate", "estimate"), ("estimate", "react"), ("avail_est", "estimate"), ("certified", "estimate"), ("estimate", "oracle"))}
B = load("ops_budget")
for u in sorted({r["units"] for r in B}):
    rows = [r for r in B if r["units"] == u]
    res["budget"][u] = {a: suc("same", a, "depth", deep, rows).mean() for a in dict.fromkeys(k.split("|")[1] for k in rows[0]["res"])}
res["verdict"] = {"G1 gate prevents overdraft": bool(g1), "G2 gate beats a fuel light": bool(g2), "S1 gated straying beats staying home": bool(s1),
                  "O1 certified beats untested and library": bool(o1), "O2 certified beats the simple composers": bool(o2),
                  "C1+C2 familiarity penalty helps": bool(c1 and c2)}
json.dump(res, open(f"{out}/results.json", "w"), indent=1)
print(json.dumps({k: res[k] for k in ("primary", "verdict")}, indent=1))
