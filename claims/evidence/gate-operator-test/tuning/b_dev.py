import os, sys, time, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from multiprocessing import Pool
import numpy as np
from b_run import *
cfg = json.loads(sys.argv[1]); arms = sys.argv[2].split(","); S = int(sys.argv[3]); n = int(sys.argv[4]); draws = sys.argv[5].split(",")
if __name__ == "__main__":
    t = time.time()
    with Pool(int(sys.argv[6]) if len(sys.argv) > 6 else 4) as p: R = p.map(one, [(s, cfg, arms, n, draws) for s in range(S)], chunksize=1)
    print(cfg, "%.0fs" % (time.time() - t))
    for k in R[0]["info"]: print(" ", k, {m: round(float(np.mean([r["info"][k][m] for r in R])), 1) for m in R[0]["info"][k]})
    for dr in draws:
        for a in arms:
            v = np.array([[r['res'][f'{dr}|{a}|{k}|{x}'][0] for k, _, _, x in SHAPES] for r in R]).mean(0)
            print(f"  {dr:5s}{a:14s} depth1-3 {v[:3].mean():.3f}  depth6-8 {v[5:8].mean():.3f}  width4-5 {v[11:].mean():.3f}")
