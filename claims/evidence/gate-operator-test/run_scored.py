"""The scored run. Usage: python run_scored.py gate|ops|ops_budget SHARD NSHARDS OUTDIR"""
import json, os, sys
from gate_world import run
from b_run import one, ARMS
part, shard, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
GATE = ["greedy", "egreedy", "egreedy_light", "planetes_off", "planetes_mean", "planetes_light", "planetes_gate"]
WORLDS = dict(harsh={}, calm=dict(mire=1.), mild=dict(mire=15.), severe=dict(mire=60.), oldmaze=dict(old=True))
os.makedirs(out, exist_ok=True)
with open(f"{out}/{part}-{shard}.jsonl", "w") as f:
    if part == "gate":
        for s in range(3000 + shard, 3200, n):
            for w, o in WORLDS.items():
                for a in GATE: f.write(json.dumps(dict(run((a, s, o)), world=w)) + "\n")
    elif part == "ops":
        for s in range(4000 + shard, 4200, n):
            f.write(json.dumps(one((s, {}, [a[0] for a in ARMS], 10, ["same", "flat"]))) + "\n"); f.flush()
    else:
        for s in range(4000 + shard, 4060, n):
            for u in (100_000, 400_000):
                r = one((s, {"all": {"units": u}}, ["certified", "all", "library", "estimate", "react", "ownmap", "oracle"], 10, ["same"]))
                f.write(json.dumps(dict(r, units=u)) + "\n"); f.flush()
