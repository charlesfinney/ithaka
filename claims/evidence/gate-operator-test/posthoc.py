"""After-the-fact checks, written AFTER the scored results were seen. They change no verdict.
A  own map plus search with the estimate window it was tuned with (30, not 10)
B  no energy limit: does the pilot's Planetes advantage return, with and without the 30 free days?"""
import json, sys
from multiprocessing import Pool
import numpy as np
from gate_world import run
from b_run import one
deep = (6, 7, 8); ci = lambda d: "%.3f ± %.3f" % (np.mean(d), 1.972 * np.std(d, ddof=1) / len(d) ** .5)
if __name__ == "__main__":
    with Pool(2) as p:
        if sys.argv[1] == "A":
            R = p.map(one, [(s, {"window": 30}, ["certified", "ownmap"], 10, ["same"]) for s in range(4000, 4200)], chunksize=2)
            v = {a: np.array([[r["res"][f"same|{a}|depth|{x}"][0] for x in deep] for r in R]).mean(1) for a in ("certified", "ownmap")}
            print("A certified", ci(v["certified"]), "| own map", ci(v["ownmap"]), "| difference", ci(v["certified"] - v["ownmap"]))
        else:
            for old in (True, False):
                for child in (0, 30):
                    o = dict(old=old, child=child, mire=1., income=1e9, cap=1e9); A = ("greedy", "egreedy", "planetes_off")
                    R = p.map(run, [(a, s, o) for a in A for s in range(3000, 3200)], chunksize=5)
                    g = {a: R[i * 200:i * 200 + 200] for i, a in enumerate(A)}
                    f = lambda a, k: np.array([r[k] for r in g[a]], float)
                    print("B", "pilot maze" if old else "random mazes", f"free days {child}", *(f"| Planetes - {b}: recovery {ci(f('planetes_off', 'rec') - f(b, 'rec'))}, reward {ci(f('planetes_off', 'total') - f(b, 'total'))}" for b in A[:2]), flush=True)
