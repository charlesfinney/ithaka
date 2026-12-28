"""Practice only. Every arm gets the same number of random settings, each tried on the same practice worlds.
python tuneA.py ARM [N_SETTINGS] [N_WORLDS]"""
import sys, json, numpy as np
from multiprocessing import Pool
from bedA import *

def pools():
    z = np.load('d/feat-train-0.npz'); ids = np.sort(z['idx']); perm = np.random.default_rng(5).permutation(ids)
    X, y, basis = load('train', basis_rows=perm[:3000])
    return X, y, basis, perm[:3000], perm[3000:]

def sample(arm, g):
    p = dict(rate=float(10 ** g.uniform(-1, 1.3)), b=float(g.choice([.02, .05, .1, .2])))
    if arm == 'trunc': p['z'] = float(g.uniform(.5, 4))
    if arm == 'smallloss': p['conf'] = float(g.uniform(.2, .95))
    if arm == 'stress_err': p.update(k=float(10 ** g.uniform(0, 2)), th=float(g.uniform(0, .5)), bs=float(g.choice([.002, .005, .01])))
    if arm == 'cortisol': p.update(k=float(10 ** g.uniform(0, 2)), th=float(g.uniform(0, .5)), bs=float(g.choice([.002, .005, .01])), a=float(10 ** g.uniform(-.5, 1.3)), m=int(g.choice([2, 3, 5, 8])), np=int(g.choice([10, 20, 40, 80])))
    if arm == 'shadow': p.update(k=float(10 ** g.uniform(0, 2)), th=float(g.uniform(-.3, .3)), rate_s=float(10 ** g.uniform(-1, 1.3)), decay_s=float(g.choice([0, .001, .003, .01])))
    if arm == 'replay': p.update(k=int(g.choice([1, 2, 4])), size=int(g.choice([100, 300, 1000])))
    if arm == 'ewc': p.update(lam=float(10 ** g.uniform(0, 4)), fd=float(g.choice([.001, .01, .05])), ad=float(g.choice([.001, .005, .02])))
    return p

def job(a):
    arm, p, seeds = a
    R = [score(run(X, W[s], arm, p), W[s]) for s in seeds]
    return {k: float(np.mean([r[k] for r in R])) for k in R[0]}

def init(seeds, pool):
    global X, W
    X, y, _, prac, fresh = pools(); P = {'practice': prac, 'fresh': fresh}[pool]
    W = {s: stream(y, P, s) for s in seeds}

if __name__ == '__main__':
    arm = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 40; nw = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    seeds = list(range(1000, 1000 + nw)); g = np.random.default_rng(42)
    P = [sample(arm, g) for _ in range(n)]
    with Pool(int(sys.argv[4]) if len(sys.argv) > 4 else 4, initializer=init, initargs=(seeds, 'practice')) as pool:
        R = pool.map(job, [(arm, p, seeds) for p in P])
    best = int(np.argmax([r['all'] for r in R]))
    print(json.dumps(dict(arm=arm, best=R[best], p=P[best], next=sorted([round(r['all'], 4) for r in R])[-4:-1])), flush=True)
