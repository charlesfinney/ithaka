"""Test 3: does expected reuse rank strays better than learning progress alone?

World (Lockworld 3). A task is a line of d rooms joined by d locked doors. Keys
lie in the rooms. Each key works once. Door k must be opened with a key found in
rooms 0..k. Every room also has side cupboards: locked, empty, never needed in
the task itself. A failed key jams the lock for good half of the time and the
task is lost. A key colour can fit several door colours, so spending the wrong
key strands the agent later: that is why planning matters. Practice layouts hold one
spare key per room; blueprints and final tasks hold none.

Door colours. near: on the path in practice. deep: in practice only on
cupboards, on the path from level 4 on. dull: only ever on cupboards. noisy:
cupboards that open at random. The agent is told none of this.
Halfway through training, half of the colours of each kind get new rules.

Agents practise on depth 1 to 3 and are scored on depth 6 to 8. They differ only
in how they rank strays. One stray = try one held key on one cupboard, or a key
other than the planned one on the door ahead. All agents see the same
blueprints: layouts of future tasks at depth 1 to 8 that cannot be practised.
Units: steps walked plus matrix cells the planner looks up. Same total for all.
"""
import math, random
import numpy as np
from scipy.optimize import linear_sum_assignment

K = 14                      # key colours
KINDS = dict(near=5, deep=5, dull=8, noisy=2)
JAM = .5
A0, B0 = .3, 1.7            # prior belief about an untried pair: 15% likely to work
W = dict(units=30_000, extra=0, pextra=1, cup=2, nblue=40, refresh=10, bsample=10, swap=False, trivia=True, wild=.2, window=10, bill=1)
RANKS = ["none", "random", "lp", "lpc", "bcount", "pcount", "reuse", "reuse_free", "oracle"]


def draw_row(r):
    k = r.sample(range(K), 4); q = [0.] * K
    q[k[0]] = q[k[1]] = .98
    q[k[2]], q[k[3]] = r.uniform(.5, .8), r.uniform(.5, .8)
    return q


class World:
    def __init__(self, seed, p):
        r = random.Random(seed * 7919 + 11)
        self.kind = [k for k, n in KINDS.items() for _ in range(n)]
        self.C = len(self.kind)
        self.of = {k: [j for j in range(self.C) if self.kind[j] == k] for k in KINDS}
        self.a = [[.5] * K if self.kind[j] == "noisy" else draw_row(r) for j in range(self.C)]
        self.b = [x[:] for x in self.a]
        for k in ("near", "deep", "dull"):
            for j in r.sample(self.of[k], len(self.of[k]) // 2): self.b[j] = draw_row(r)
        self.deep0 = self.of["deep"]
        # no-warning world: the final tasks need some dull colours, no longer the deep ones
        self.deep1 = r.sample(self.of["dull"], len(self.deep0)) if p["swap"] else self.deep0
        self.cups = self.of["deep"] + (self.of["dull"] + self.of["noisy"] if p["trivia"] else [])


class Task:
    """dc: colour of door k. kc, kr: colour and room of every key. cu: cupboards (room, colour, distance)."""
    def __init__(self, r, w, p, d, truth, deep, extra=None):
        self.d = d; extra = p["extra"] if extra is None else extra
        self.dc = [r.choice(w.of["near"]) if k < 3 or r.random() < .3 else r.choice(deep) for k in range(d)]
        self.kc, self.kr = [], []
        for k, j in enumerate(self.dc):
            self.kc.append(r.choice([i for i in range(K) if truth[j][i] > .9])); self.kr.append(r.randint(0, k))
        for room in range(d):
            for _ in range(extra): self.kc.append(r.randrange(K)); self.kr.append(room)
        o = r.sample(range(len(self.kc)), len(self.kc))   # shuffled, so that key order says nothing
        self.kc = [self.kc[x] for x in o]; self.kr = [self.kr[x] for x in o]
        self.cu = [(room, r.choice(w.cups), r.randint(4, 30)) for room in range(d) for _ in range(p["cup"])]
        self.kc = np.array(self.kc); self.kr = np.array(self.kr)


def plan(t, k0, used, rate):
    """Best key for each door from k0 on: maximum product of success rates. Returns keys, cells looked up."""
    ks = np.flatnonzero(~used); ds = np.arange(k0, t.d)
    c = -np.log(np.maximum(rate[np.ix_(np.array(t.dc)[k0:], t.kc[ks])], 1e-9))
    c = np.where(t.kr[ks][None, :] <= ds[:, None], c, 60.)
    if len(ks) < len(ds): c = np.hstack([c, np.full((len(ds), len(ds) - len(ks)), 60.)])
    a, b = linear_sum_assignment(c)
    return [(ks[x] if x < len(ks) and c[y, x] < 59 else None) for y, x in zip(a, b)], c.size


def solve(t, truth, rate, r, how="plan"):
    used = np.zeros(len(t.kc), bool); k = 0
    while k < t.d:
        if how == "plan": x = plan(t, k, used, rate)[0][0]
        else:                                  # one step at a time
            o = [(rate[t.dc[k]][t.kc[i]], r.random(), i) for i in range(len(t.kc)) if not used[i] and t.kr[i] <= k]
            x = max(o)[2] if o else None
        if x is None or rate[t.dc[k]][t.kc[x]] <= 0: return 0
        used[x] = True
        if r.random() < truth[t.dc[k]][t.kc[x]]: k += 1
        elif r.random() < JAM: return 0
    return 1


class Mind:
    def __init__(self, C, window):
        self.h = [[[] for _ in range(K)] for _ in range(C)]; self.n = np.zeros((C, K)); self.wn = window
        self.rate = np.full((C, K), A0 / (A0 + B0)); self.nar = np.zeros((C, K)); self.use = np.zeros((C, K))
        for j in range(C):
            for i in range(K): self.upd(j, i)

    def upd(self, j, i):
        h = self.h[j][i]; a, b = A0 + sum(h), B0 + len(h) - sum(h); m = a + b
        self.rate[j, i] = a / m
        # expected narrowing: drop in the belief's standard deviation from one more trial
        self.nar[j, i] = math.sqrt(a * b / (m * m * (m + 1))) * (1 - math.sqrt((A0 + B0 + self.n[j, i]) / (A0 + B0 + self.n[j, i] + 1)))

    def note(self, j, i, ok):
        h = self.h[j][i]; old = self.rate[j, i]; h.append(ok); self.n[j, i] += 1
        if len(h) >= 5 and all(abs(o - old) > .5 for o in h[-2:]) and h[-1] == h[-2]:   # the rule seems to have changed
            del h[:-2]; self.n[j, i] = 2
        del h[:-self.wn]; self.upd(j, i)


def uses(tasks, rate, C):
    """How often each operator is chosen when planning through these tasks."""
    N = np.zeros((C, K)); cells = 0
    for t, q in zip(tasks, rate):
        ks, c = plan(t, 0, np.zeros(len(t.kc), bool), q); cells += c
        for k, x in enumerate(ks):
            if x is not None: N[t.dc[k], t.kc[x]] += 1
    return N / len(tasks), cells


def train(seed, rank, over):
    p = dict(W, kappa=.3, q=.5); p.update(over)
    w = World(seed, p); r = random.Random(seed * 613 + 3); g = np.random.default_rng(seed * 17 + 5)
    tr = random.Random(seed * 101 + 9); br = random.Random(seed * 211 + 1); C = w.C
    A, B = np.array(w.a), np.array(w.b)
    blue = [Task(br, w, p, 1 + n % 8, w.a, w.deep0) for n in range(p["nblue"])]
    cnt = np.zeros((C, 1))
    for t in blue:
        for j in t.dc: cnt[j] += 1 / len(blue)
    if rank == "oracle":
        fin = [Task(br, w, p, 6 + n % 3, w.b, w.deep1) for n in range(60)]
        orc, _ = uses(fin, [B] * 60, C)
    m = Mind(C, p["window"]); units = stray_u = 0.; N = np.zeros((C, K)); next_f = 0.
    avg = None; spent = dict.fromkeys(KINDS, 0.); plan_u = 0.; marks = []; nstray = 0; free_u = 0.
    while units < p["units"]:
        now = lambda: A if units < p["units"] / 2 else B
        t = Task(tr, w, p, tr.randint(1, 3), now(), w.deep0, p["pextra"])
        used = np.zeros(len(t.kc), bool); k = 0; jam = False; tried = set(); fresh = True
        while k < t.d and not jam and units < p["units"]:
            if rank in ("reuse", "reuse_free") and units >= next_f and p["kappa"] > 0:
                bs = [blue[x] for x in g.choice(len(blue), p["bsample"], replace=False)]
                draws = []
                for _ in bs:                   # plan under rates drawn from the agent's own beliefs
                    s = np.array([[A0 + sum(h) for h in row] for row in m.h]); f = np.array([[B0 + len(h) - sum(h) for h in row] for row in m.h])
                    draws.append(g.beta(s, f))
                f1, c = uses(bs, draws, C); N = .5 * N + .5 * f1 if next_f else f1
                units += c * p["bill"]; stray_u += c * p["bill"]; plan_u += c; next_f += p["units"] / p["refresh"]
            held = [i for i in range(len(t.kc)) if not used[i] and t.kr[i] <= k]
            ks, c = plan(t, k, used, m.rate); units += c; home = ks[0]
            if rank != "none" and stray_u < p["kappa"] * units and held:
                opt = [(cu[1], i, cu[2], n) for n, cu in enumerate(t.cu) if cu[0] == k and n not in tried for i in held]
                opt += [(t.dc[k], i, 4, -1) for i in held if i != home]
                if opt:
                    j = np.array([o[0] for o in opt]); i = t.kc[[o[1] for o in opt]]; cost = np.array([o[2] for o in opt], float)
                    L = m.nar[j, i]; mode = rank
                    if rank == "reuse_free": mode = "lp" if free_u <= p["wild"] * stray_u else "reuse"
                    s = {"random": lambda: g.random(len(opt)), "lp": lambda: L, "lpc": lambda: L / cost,
                         "bcount": lambda: L * cnt[j, 0] / cost, "pcount": lambda: L * (1 + m.use[j, i]) / cost,
                         "reuse": lambda: L * N[j, i] / cost, "oracle": lambda: L * orc[j, i] / cost if rank == "oracle" else None}[mode]()
                    x = int(np.argmax(s + 1e-12 * g.random(len(opt)))); top = float(s[x])
                    if mode == rank: avg = top if avg is None else .98 * avg + .02 * top
                    go = top > 0 and (mode != rank or rank == "random" or top >= p["q"] * avg)
                    if go:
                        ok = int(r.random() < now()[j[x]][i[x]]); m.note(j[x], i[x], ok); used[opt[x][1]] = True
                        units += cost[x]; stray_u += cost[x]; spent[w.kind[j[x]]] += cost[x]; nstray += 1
                        if rank == "reuse_free" and mode == "lp": free_u += cost[x]
                        if rank in ("reuse", "reuse_free"): marks.append((N[j[x], i[x]], int(j[x]), int(i[x])))
                        if opt[x][3] >= 0: tried.add(opt[x][3])
                        elif ok: k += 1
                        else: jam = r.random() < JAM
                        continue
            if home is None: break
            j, i = t.dc[k], t.kc[home]; ok = int(r.random() < now()[j][i]); m.note(j, i, ok); m.use[j, i] += 1
            used[home] = True; units += 8
            if ok: k += 1
            else: jam = r.random() < JAM
    return m, w, dict(spent=spent, plan=plan_u, nstray=nstray, stray=stray_u, marks=len(marks)), N


def certified(m):
    """Secondary scoring: at least 90% belief (flat prior) in a success rate above 0.7. Six straight successes suffice."""
    Z = np.zeros_like(m.rate)
    for j in range(Z.shape[0]):
        for i in range(K):
            h = m.h[j][i]; s, f = sum(h), len(h) - sum(h); n = s + f + 1
            if sum(math.comb(n, x) * .7 ** x * .3 ** (n - x) for x in range(s + 1)) >= .9: Z[j, i] = 1
    return Z


def score(m, w, p, seed, depths=range(1, 9), n=20, extra=()):
    """Share of fresh final tasks solved, by depth, on tasks and luck shared by all agents."""
    B = np.array(w.b); out = {}
    for d in depths:
        tr = random.Random(f"{seed}-eval-{d}"); ts = [Task(tr, w, p, d, w.b, w.deep1) for _ in range(n)]
        for lab, rate, how in [("est", m.rate if m else B, "plan"), *extra]:
            out[f"{lab}|{d}"] = sum(solve(t, B, rate, random.Random(f"{seed}-{d}-{x}"), how) for x, t in enumerate(ts)) / n
    return out
