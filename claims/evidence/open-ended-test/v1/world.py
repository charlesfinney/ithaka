"""Maze test 5: a world that never runs out of new kinds of tasks.

Every era brings NEW skills and KINDS new kinds of tasks. The generator has no last era; a run stops only
because the test does. A task needs 2 to 5 skills and is solved when every one succeeds.

Skills. Learnable: practice raises the success rate along a curve, but only as fast as its weakest
prerequisite allows (dial `lock`: 0 = prerequisites do not matter, 1 = no progress without them). Prerequisites come from earlier skills, so depth grows for ever. Dull: learnable, never
needed by a task or by a useful skill. Noisy: succeeds at a fixed random rate, whatever the practice.
The agent is not told which is which.

What future tasks need: with chance `rho` a skill that is needed already or builds on one that is (the future
resembles the past), otherwise any useful skill, whether anyone ever needed it or not.

Every seed is another world: the eight dials in DIALS are drawn fresh for each seed, so no single hand-picked
world decides. One attempt at one skill costs 1 unit. All agents get the same units per era.
Home = attempt a current task (stops at the first failure). Stray = practise one chosen skill.
"""
import numpy as np
from numba import njit

NEW, KINDS, LIVE, ERAS = 12, 2, 3, 60
MAXD = 5
# name: (low, high, log scale)
DIALS = dict(rho=(0, 1, 0), noise=(0, .4, 0), dull=(0, .6, 0), units=(75, 300, 1), late=(1, 8, 1), lock=(0, 1, 0), shape=(1, 3, 0), reach=(1, 8, 1))
NONE, RANDOM, LEARN, PLAN, COUNT, ORACLE = range(6)
AGENTS = dict(none=NONE, random=RANDOM, learn=LEARN, plan=PLAN, count=COUNT, oracle=ORACLE)


def make(seed, eras=ERAS, fix=None, dials=DIALS):
    g = np.random.default_rng([seed, 5])
    d = {}
    for k, (a, b, lg) in dials.items():
        u = g.random(); d[k] = float(np.exp(np.log(a) + u * np.log(b / a)) if lg else a + u * (b - a))
    d.update(fix or {})
    n = NEW * eras; typ = np.zeros(n, np.int8); pre = np.full((n, 2), -1); m = np.exp(g.uniform(np.log(3), np.log(12), n))
    p0 = g.uniform(.1, .9, n); kinds = np.full((KINDS * eras, MAXD), -1); needed = np.zeros(n, bool); line = np.zeros(n, bool)
    def pick(pool, e, age):                       # older skills are less likely, mean age about `age` eras
        w = np.exp(-(e - pool // NEW) / age); return int(g.choice(pool, p=w / w.sum()))
    for e in range(eras):
        for i in range(e * NEW, (e + 1) * NEW):   # typ 0 useful, 1 dull, 2 noisy
            typ[i] = 2 if g.random() < d["noise"] else (1 if g.random() < d["dull"] else 0)
            if e == 0 and i < 4: typ[i] = 0
            if e == 0 or typ[i] == 2: continue
            old = np.arange(e * NEW); pool = old[typ[old] == 0] if typ[i] == 0 else old[typ[old] < 2]
            for c in range(g.integers(1, 3)): pre[i, c] = pick(pool, e, d["reach"])
            if typ[i] == 0: line[i] = any(needed[q] for q in pre[i] if q >= 0)
        for k in range(e * KINDS, (e + 1) * KINDS):
            have = np.arange((e + 1) * NEW); use = have[typ[have] == 0]; got = []
            for c in range(g.integers(2, MAXD + 1)):
                like = use[needed[use] | line[use]]; pool = like if len(like) and g.random() < d["rho"] else use
                pool = pool[~np.isin(pool, got)]
                if len(pool): got.append(pick(pool, e, d["late"]))
            kinds[k, :len(got)] = got
        for k in range(e * KINDS, (e + 1) * KINDS):
            for q in kinds[k]:
                if q >= 0: needed[q] = True
        q = np.arange((e + 1) * NEW); line[q] |= (typ[q] == 0) & (needed[np.maximum(pre[q], 0)] & (pre[q] >= 0)).any(1)
    return dict(typ=typ, pre=pre, m=m, p0=p0, kinds=kinds, dials=d, eras=eras)


# settings vector shared by all agents; each agent reads only its own entries
S = dict(kappa=0, recent=1, skip=2, signal=3, window=4, eps=5, first=6, greedy=7, fade=8, child=9, uselp=10, rest=11, horizon=12)
def vec(**k):
    v = np.zeros(len(S)); v[S["recent"]] = 1e9; v[S["window"]] = 16; v[S["fade"]] = .8; v[S["horizon"]] = 10
    for a, b in k.items(): v[S[a]] = b
    return v


@njit(cache=True)
def run(typ, pre, m, p0, kinds, eras, units, h, lock, agent, v, seed, checks=10):
    np.random.seed(seed)
    n = typ.size; x = np.zeros(n); s = np.where(typ == 2, p0, 0.); tries = np.zeros(n); W = int(v[4])
    hist = np.zeros((n, W)); fast = np.zeros(n); slow = np.zeros(n)      # outcomes seen by the agent
    score = np.zeros(eras); ready = np.zeros(eras); spent = np.zeros(3); val = np.zeros(n); need = np.zeros(n); direct = np.zeros(n)
    est = np.zeros(n); lp = np.zeros(n); solved = np.zeros(kinds.shape[0])

    def attempt(i):
        ok = 1. if np.random.random() < s[i] else 0.
        if typ[i] < 2:
            gate = 1.
            for q in pre[i]:
                if q >= 0: gate = min(gate, s[q])
            x[i] += 1 - lock * (1 - gate); s[i] = 1 - np.exp(-(x[i] / m[i]) ** h)
        hist[i, int(tries[i]) % W] = ok; tries[i] += 1
        a = 2. / (W / 2 + 1)
        if tries[i] == 1: fast[i] = slow[i] = 0.
        fast[i] += a * (ok - fast[i]); slow[i] += a / 4 * (ok - slow[i])
        k = int(min(tries[i], W)); est[i] = hist[i, :k].sum() / k         # success rate over the window
        sg = int(v[3])
        if sg == 0:                                                        # newer half against older half
            hn = k // 2; new = 0.; old = 0.
            for z in range(k):
                o = hist[i, int(tries[i] - 1 - z) % W]
                if z < hn: new += o
                elif z < 2 * hn: old += o
            lp[i] = abs(new - old) / hn if hn else 0.
        elif sg == 1: lp[i] = abs(fast[i] - slow[i])                       # fast against slow average
        else:                                                              # expected narrowing, as in maze test 3
            a1 = .3 + est[i] * k; b1 = 1.7 + (1 - est[i]) * k; t = a1 + b1
            lp[i] = np.sqrt(a1 * b1 / (t * t * (t + 1))) * (1 - np.sqrt((2 + tries[i]) / (3 + tries[i])))
        return ok

    def weigh(e, avail):                                                   # expected needs, passed on to prerequisites
        orc = agent == 5
        if orc:
            need[:avail] = 0
            for k in range(max(0, (e - 2)) * 2, min(eras, e + int(v[12])) * 2):
                w = v[8] ** max(0, k // 2 - e)
                for q in kinds[k]:
                    if 0 <= q < avail: need[q] += w
        else:
            need[:avail] = direct[:avail]
            if v[9] > 0:                                                   # what builds on needed skills may be needed next
                for i in range(avail):
                    b = 0.
                    for q in pre[i]:
                        if q >= 0: b = max(b, direct[q])
                    need[i] += v[9] * b
        for i in range(avail - 1, -1, -1):
            if need[i] <= 0: val[i] = 0; continue
            r = s if orc else est; gate = 1.
            for q in pre[i]:
                if q >= 0: gate = min(gate, r[q])
            for q in pre[i]:
                if q >= 0: need[q] += need[i] * (1 - r[i]) * (1 - r[q]) * (lock if orc else 1.)
            val[i] = need[i] * (gate + .02) * (1 - r[i])
            if orc: val[i] = 0. if typ[i] == 2 else need[i] * (1 - lock * (1 - gate) + .02) * (1 - r[i]) / m[i]
            if not orc and v[10] > 0: val[i] *= lp[i] + .1 if tries[i] >= 4 else .5

    def draw(e, avail, skip):
        lo = max(0, int(avail - v[1] * 12)); c = 0; best = -1
        for i in range(lo, avail):
            if skip and tries[i] >= 4 and est[i] >= v[2]: continue
            c += 1
            if np.random.random() < 1. / c: best = i
        return best if best >= 0 else np.random.randint(lo, avail)

    for e in range(eras):
        avail = (e + 1) * 12; u = 0.; stray = 0.; lo = max(0, e - 2) * 2; hi = (e + 1) * 2; nc = 0; since = 99
        direct *= v[8]
        for k in range(e * 2, hi):
            for q in kinds[k]:
                if q >= 0: direct[q] += 1
        while True:
            while nc < checks and u >= nc * units / checks:                # exact chance to solve a current task
                tot = 0.
                for k in range(lo, hi):
                    pr = 1.
                    for q in kinds[k]:
                        if q >= 0: pr *= s[q]
                    tot += pr; solved[k] = max(solved[k], pr)
                score[e] += tot / (hi - lo) / checks
                if nc == 0: ready[e] = tot / (hi - lo)
                nc += 1
            if u >= units: break
            if agent != 0 and stray < v[0] * (u + 1):
                if agent == 1: i = draw(e, avail, v[2] < 1)
                elif agent == 4:
                    i = -1; b = 1e18
                    for z in range(avail):
                        if tries[z] >= 4 and est[z] >= v[2]: continue
                        c = tries[z] + np.random.random()
                        if c < b: b = c; i = z
                    if i < 0: i = np.random.randint(avail)
                elif agent == 2:
                    if np.random.random() < v[5]: i = draw(e, avail, v[2] < 1)
                    else:
                        i = -1; b = -1.; tot = 0.
                        for z in range(avail):
                            c = lp[z] if tries[z] >= v[6] else 1.
                            if v[7] > 0: c = c + 1e-9 * np.random.random()
                            else:
                                tot += c; c = 1. if tot > 0 and np.random.random() * tot < lp_or(lp[z], tries[z], v[6]) else -1.
                                if c > 0: i = z
                                continue
                            if c > b: b = c; i = z
                        if i < 0: i = np.random.randint(avail)
                else:
                    if since >= 5: weigh(e, avail); since = 0
                    i = -1; b = 0.
                    for z in range(avail):
                        if val[z] > b: b = val[z]; i = z
                    since += 1
                    if i < 0 or b < v[11]: i = draw(e, avail, True)        # nothing worth planning: stray at random, never idle
                attempt(i); u += 1; stray += 1; spent[typ[i]] += 1
            else:
                k = np.random.randint(lo, hi)
                for q in kinds[k]:
                    if q >= 0:
                        u += 1
                        if attempt(q) == 0: break
    return score, ready, spent, solved


@njit(cache=True)
def lp_or(a, t, first): return a if t >= first else 1.


def go(w, name, v, seed):
    d = w["dials"]
    return run(w["typ"], w["pre"], w["m"], w["p0"], w["kinds"], w["eras"], d["units"], d["shape"], d["lock"], AGENTS[name], v, seed * 31 + 7)
