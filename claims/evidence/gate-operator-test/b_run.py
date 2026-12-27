"""One seed of tests B and C: train, then test every composer on the same tasks."""
import random
import operator_world as ow
from operator_world import *
SHAPES = [("depth", d, 1, d) for d in range(1, 9)] + [("width", 2, w, w) for w in range(1, 6)]
# (label, training run, composer)
ARMS = [("certified", "cert", "certified"), ("all", "plain", "all"), ("library", "plain", "library"),
        ("estimate", "plain", "estimate"), ("react", "plain", "react"), ("ownmap", "plain", "ownmap"),
        ("oracle", "plain", "oracle"), ("cert+estimate", "cert", "estimate"),
        ("avail", "avail", "certified"), ("count", "count", "certified"),
        ("avail_est", "avail0", "estimate")]

def one(job):
    seed, cfg, arms, n, draws = job
    base = dict(cfg.get("all", {}))
    ow.MAP_MIN = cfg.get("map_min", ow.MAP_MIN); ow.LIB = cfg.get("lib", ow.LIB)
    runs = {"cert": dict(cs=cfg.get("cs", .3)), "plain": dict(cs=0.), "avail": dict(cs=cfg.get("cs", .3), eta=cfg.get("eta", .5)),
            "count": dict(cs=cfg.get("cs", .3), count=True), "avail0": dict(cs=0., eta=cfg.get("eta", .5))}
    for k in ("plain", "avail0"): runs[k]["window"] = cfg.get("window", 10)
    need = {"cert"} | {a[1] for a in ARMS if a[0] in arms}
    kn = {k: train(seed, dict(base, **runs[k])) for k in need}
    if "plain" in kn: kn["plain"]["lib_n"] = len(kn["cert"]["cert"])
    out = dict(seed=seed, info={}, res={})
    for k, v in kn.items():
        good = {(j, i) for j in range(C) for i in range(C) if v["truth"][j][i] > .9}
        off = {x for x in v["cert"] if v["habit"][x[0]][x[1]] < .1}
        out["info"][k] = dict(cert=len(v["cert"]), cert_true=len(v["cert"] & good), off_band=len(off & good), tried=v["n_tried"])
    cap = base.get("cap", BASE["cap"])
    for draw in draws:
        v = next(iter(kn.values()))
        wk, wd = (v["wk"], v["wd"]) if draw == "same" else ([1] * C, [1] * C)
        for kind, d, w, x in SHAPES:
            tr = random.Random(f"{seed}-{draw}-{kind}-{x}")
            tasks = [Task(tr, v["truth"], d, w, wk, wd) for _ in range(n)]
            for lab, run_, mode in ARMS:
                if lab not in arms: continue
                sc = scores(kn[run_], mode); r = random.Random(f"{seed}-{kind}-{x}-luck")
                a = [solve(t, kn[run_]["truth"], mode, sc, cap, r) for t in tasks]
                fl = [q for q in a if q[2]]
                out["res"][f"{draw}|{lab}|{kind}|{x}"] = [sum(q[0] for q in a) / n, sum(q[1] for q in a), sum(q[2] for q in a),
                                                         len(fl), sum(q[0] for q in fl)]
    return out
