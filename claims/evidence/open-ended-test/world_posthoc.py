"""Maze test 5: a world that never runs out of new kinds of tasks.

Every era brings NEW skills and KINDS new kinds of tasks. The generator has no last era; a run stops only
because the test does. A task needs 2 to 5 skills and is solved when every one succeeds.

Skills. Learnable: practice raises the success rate along a curve, but only as fast as its weakest
prerequisite allows (dial `lock`: 0 = prerequisites do not matter, 1 = no progress without them). Prerequisites come from earlier skills, so depth grows for ever. Dull: learnable, never
needed by a task or by a useful skill. Noisy: succeeds at a fixed random rate, whatever the practice.
The agent is not told which is which.

What future tasks need: with chance `rho` a skill that is needed already or builds on one that is (the future
resembles the past), otherwise any useful skill, whether anyone ever needed it or not.

Every seed is another world: the nine dials in DIALS are drawn fresh for each seed, so no single hand-picked
world decides. One attempt at one skill costs 1 unit. All agents get the same units per era.
A kind of task stays for `live` eras (1, 2 or 3), then newer kinds replace it.
Home, the same for all agents: practise what the current tasks need and lack, prerequisites included.
Stray: practise a skill for any other reason. Agents differ ONLY in how they stray. Spare units (nothing left
to do at home) go to straying too.
"""
import numpy as np
from numba import njit

NEW, KINDS, ERAS = 12, 2, 60
MAXD = 5
# name: (low, high, log scale)
DIALS = dict(rho=(0, 1, 0), noise=(0, .4, 0), dull=(0, .6, 0), units=(40, 300, 1), late=(1, 8, 1), lock=(0, 1, 0), shape=(1, 3, 0), reach=(1, 8, 1), live=(1, 4, 0))
AGENTS = dict(none=0, random=1, learn=2, plan=3, count=4, oracle=5, ideal=6, chem=7, fixed=7)   # chem: signals tune the straying; fixed: the same agent, all gains zero; ideal: sees its true progress, a diagnosis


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


# Self-tuning signals (agent 7) are engineering analogies after Doya (2002), not biology:
# dopamine D = learning progress against its usual level; stress C = unmet everyday need against its usual level;
# noradrenaline sets how random the choice is; serotonin sets patience, how long a stray stays with one skill.
# They act on each other through gx. mu lets the base settings drift toward what helped (perturb, compare, keep).
# settings vector: hwin, hlp, rest = home (equal for all agents); the others steer the straying
S = dict(kappa=0, recent=1, skip=2, signal=3, window=4, eps=5, first=6, greedy=7, fade=8, child=9, uselp=10, rest=11, horizon=12, hwin=13, hlp=14, pat=15, gd=16, gs=17, gn=18, gp=19, gx=20, mu=21)
def vec(**k):
    v = np.zeros(len(S)); v[S["recent"]] = 1e9; v[S["window"]] = 16; v[S["fade"]] = .8; v[S["horizon"]] = 10; v[S["hwin"]] = 8; v[S["skip"]] = 2; v[S["rest"]] = .05
    for a, b in k.items(): v[S[a]] = b
    return v


@njit(cache=True)
def run(typ, pre, m, p0, kinds, eras, units, h, lock, live, agent, v, seed, checks=10):
    np.random.seed(seed)
    n = typ.size; x = np.zeros(n); s = np.where(typ == 2, p0, 0.); tries = np.zeros(n); W = int(v[4]); HW = int(v[13]); L = 32
    hist = np.zeros((n, L)); fast = np.zeros(n); slow = np.zeros(n)      # outcomes seen by the agent
    score = np.zeros(eras); ready = np.zeros(eras); spent = np.zeros(4); solved = np.zeros(kinds.shape[0])
    need = np.zeros(n); direct = np.zeros(n); vh = np.zeros(n); vs = np.zeros(n); est = np.zeros(n); lp = np.zeros(n)

    D = 0.; C = 0.; rf = rs = 0.; sf = ss = 0.; bout = -1; left = -1.; base = np.zeros(3); wob = np.zeros(3); trace = np.zeros(3); rbar = -1.; sig = np.zeros(5)

    def gate_of(i, r):
        g = 1.
        for q in pre[i]:
            if q >= 0: g = min(g, r[q])
        return g

    def gain(i):                                                           # true progress from one more try
        if typ[i] == 2: return 0.
        return 1 - np.exp(-((x[i] + 1 - lock * (1 - gate_of(i, s))) / m[i]) ** h) - s[i]

    def attempt(i):
        ok = 1. if np.random.random() < s[i] else 0.
        if typ[i] < 2:
            x[i] += 1 - lock * (1 - gate_of(i, s)); s[i] = 1 - np.exp(-(x[i] / m[i]) ** h)
        hist[i, int(tries[i]) % L] = ok; tries[i] += 1
        a = 2. / (W / 2 + 1); fast[i] += a * (ok - fast[i]); slow[i] += a / 4 * (ok - slow[i])
        k = int(min(tries[i], HW)); c = 0.
        for z in range(k): c += hist[i, int(tries[i] - 1 - z) % L]
        est[i] = c / k                                                     # recent success rate
        k = int(min(tries[i], W)); hn = k // 2; new = 0.; old = 0.; c = 0.
        for z in range(k):
            o = hist[i, int(tries[i] - 1 - z) % L]; c += o
            if z < hn: new += o
            elif z < 2 * hn: old += o
        sg = int(v[3])
        if sg == 0: lp[i] = abs(new - old) / hn if hn else 0.              # newer half against older half
        elif sg == 1: lp[i] = abs(fast[i] - slow[i])                       # fast against slow average
        else:                                                              # expected narrowing, as in maze test 3
            a1 = .3 + c; b1 = 1.7 + k - c; t = a1 + b1
            lp[i] = np.sqrt(a1 * b1 / (t * t * (t + 1))) * (1 - np.sqrt((2 + tries[i]) / (3 + tries[i])))

    def spread(avail, val, r, uselp, orc):                                 # pass needs on to prerequisites, then value each skill
        for i in range(avail - 1, -1, -1):
            if need[i] <= 0: val[i] = 0; continue
            g = gate_of(i, r)
            for q in pre[i]:
                if q >= 0: need[q] += need[i] * (1 - r[i]) * (1 - r[q]) * (lock if orc else 1.)
            if orc: val[i] = 0. if typ[i] == 2 else need[i] * (1 - lock * (1 - g) + .02) * (1 - r[i]) / m[i]
            else:
                val[i] = need[i] * (g + .02) * (1 - r[i])
                if uselp: val[i] *= lp[i] + .1 if tries[i] >= 4 else .5

    def weigh(e, avail, lo, hi):
        need[:avail] = 0
        for k in range(lo, hi):
            for q in kinds[k]:
                if q >= 0: need[q] += 1
        spread(avail, vh, est, v[14] > 0, False)
        if agent == 5:                                                     # perfect foresight, used for straying only
            need[:avail] = 0
            for k in range(hi, min(eras, e + int(v[12])) * 2):
                for q in kinds[k]:
                    if 0 <= q < avail: need[q] += v[8] ** max(0, k // 2 - e)
            spread(avail, vs, s, False, True)
        if agent == 3:                                                     # forecast: past needs, and what builds on them
            need[:avail] = direct[:avail]
            for i in range(avail):
                b = 0.
                for q in pre[i]:
                    if q >= 0: b = max(b, direct[q])
                need[i] += v[9] * b
            spread(avail, vs, est, v[10] > 0, False)

    def draw(avail):
        lo = max(0, int(avail - v[1] * 12)); c = 0
        for i in range(lo, avail): c += not (tries[i] >= 4 and est[i] >= v[2])
        if c == 0: return np.random.randint(lo, avail)
        c = np.random.randint(c)
        for i in range(lo, avail):
            if tries[i] >= 4 and est[i] >= v[2]: continue
            if c == 0: return i
            c -= 1
        return lo

    def top(val, avail):
        i = -1; b = 0.
        for z in range(avail):
            if val[z] > b: b = val[z]; i = z
        return i, b

    for e in range(eras):
        avail = (e + 1) * 12; u = 0.; stray = 0.; lo = max(0, e + 1 - live) * 2; fresh = False; hi = (e + 1) * 2; nc = 0; since = 99; ih = -1; bh = 0.; js = -1; bs = 0.
        direct *= v[8]
        for k in range(e * 2, hi):
            for q in kinds[k]:
                if q >= 0: direct[q] += 1
        if agent == 7 and v[21] > 0:                                       # did last eras' wobble leave us better prepared?
            R = 0.
            for k in range(e * 2, hi):
                pr = 1.
                for q in kinds[k]:
                    if q >= 0: pr *= est[q]
                R += pr / 2
            if rbar < 0: rbar = R
            for y in range(3):
                trace[y] = .7 * trace[y] + wob[y] / .3
                base[y] = min(2., max(-2., base[y] + v[21] * .3 * (R - rbar) * trace[y])); wob[y] = .3 * np.random.normal()
            rbar += .1 * (R - rbar)
        while True:
            while nc < checks and u >= nc * units / checks:                # exact chance to solve a current task
                tot = 0.
                for k in range(lo, hi):
                    pr = 1.
                    for q in kinds[k]:
                        if q >= 0: pr *= s[q]
                    tot += pr; solved[k] = max(solved[k], pr)
                score[e] += tot / (hi - lo) / checks
                if nc == 0:
                    for k in range(e * 2, hi):
                        pr = 1.
                        for q in kinds[k]:
                            if q >= 0: pr *= s[q]
                        ready[e] += pr / 2
                nc += 1
            if u >= units: break
            if since >= 5: weigh(e, avail, lo, hi); since = 0; ih, bh = top(vh, avail); js, bs = top(vs, avail); fresh = True
            since += 1; u += 1; kap = v[0]; eps = v[5]
            if agent == 7:
                if fresh:
                    sf += .2 * (bh - sf); ss += .02 * (bh - ss); C = 2 * sf / (sf + ss + 1e-9) - 1; D = 2 * rf / (rf + rs + 1e-9) - 1 if rs > 0 else 0.
                    fresh = False
                kap = min(.95, v[0] * np.exp(2 * v[16] * D - 2 * v[17] * C + base[0] + wob[0]))
                eps = min(1., v[5] * np.exp(2 * v[18] * (v[20] * C - D) + base[1] + wob[1]))
                sig += np.array([1., D, C, kap, eps])
            if agent == 0 or (stray >= kap * u and ih >= 0 and bh >= v[11]):
                attempt(ih if ih >= 0 else draw(avail)); spent[3] += 1; continue
            i = -1
            if agent == 4:
                b = 1e18
                for z in range(avail):
                    if tries[z] >= 4 and est[z] >= v[2]: continue
                    c = tries[z] + np.random.random()
                    if c < b: b = c; i = z
            elif agent == 3 or agent == 5:
                i = js if bs >= v[5] else -1                                        # nothing worth planning: stray at random
            elif agent >= 7 and left > 0 and bout >= 0 and not (tries[bout] >= 4 and est[bout] >= v[2]): i = bout; left = max(0., left - 1)
            elif agent == 2 or agent >= 6:
                left = -1.
                if np.random.random() >= eps:
                    tot = 0.; b = 0.; off = np.random.randint(avail)       # random start breaks ties
                    for y in range(avail):
                        z = (y + off) % avail
                        if z < avail - v[1] * 12 or (tries[z] >= 4 and est[z] >= v[2]): vs[z] = 0.; continue
                        c = gain(z) if agent == 6 else (lp[z] if tries[z] >= v[6] else 1.)
                        vs[z] = c; tot += c
                        if c > b: b = c; i = z
                    if v[7] == 0 and tot > 0:                              # choose in proportion to progress
                        c = np.random.random() * tot
                        for z in range(avail):
                            c -= vs[z]
                            if c <= 0: i = z; break
            if i < 0: i = draw(avail)
            if agent >= 7 and left < 0:                                    # a new stray: decide how long to stay with it
                bout = i; left = v[15] - 1
                if agent == 7: left = max(0., v[15] * np.exp(2 * v[19] * (D - v[20] * C) + base[2] + wob[2]) - 1)
            attempt(i); stray += 1; spent[typ[i]] += 1
            if agent == 7:
                rf += .1 * (lp[i] - rf); rs += .01 * (lp[i] - rs)
    return score, ready, spent, solved, sig


def go(w, name, v, seed):
    d = w["dials"]
    return run(w["typ"], w["pre"], w["m"], w["p0"], w["kinds"], w["eras"], d["units"], d["shape"], d["lock"], int(d["live"]), AGENTS[name], v, seed * 31 + 7)
