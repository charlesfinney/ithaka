"""Maze test 4: do checked tools reach deeper than unchecked ones at equal compute?

World (from maze test 3). A task is a line of d rooms joined by d locked doors.
Each key works once and lies in some room; door k needs a key from rooms 0..k.
A failed key jams the lock for good half of the time and the task is lost. Final
tasks hold no spare key, so there every failure is fatal (except in world `spare`). A key
colour can fit several door colours, so spending the wrong key strands the agent
later. Practice layouts hold one spare key per room; final tasks hold none.
Every room has two side cupboards: locked, empty, usable for strays.
Door colours: 5 near (on the path in practice), 5 deep (in practice only on
cupboards, on the path from level 4 on). Halfway through training half of the
colours of each kind get new rules. An operator is "open a door of colour j with a
key of colour i". For each door colour two key colours work 98% of the time,
`weak` of them 50 to 80%, the rest never.

Compute. One unit = one step walked or one matrix cell the planner looks up. Every
trainee gets the same total. A bench trial (one repeat of an operator that has
worked at least once) costs 17 units, the mean price of a cupboard stray (5 in world `cheap`).

Trainees
  plain    practice plus strays, ranked by expected narrowing per unit of cost
  checked  the same, plus a share `cs` of all units for certificates. Only bench
           trials made after discovery count towards a certificate. `need` = 3, 6
           or 10 successes in a row (more after a failure), which is 80 to 90%
           belief in a rate above .6, .7 or .8. Door colours without a certified key come
           first (the paper's gap rule). A certificate lapses after two failures,
           and after a fifth of the budget unless a fresh trial confirms it.
  bench    the same share of bench trials, placed by expected narrowing; no
           certificates anywhere. Tests whether the trials or the certificate help.
Plain rates start from a sceptical belief: an untried pair works 15% of the time.
Composers: all search for the best assignment of keys to all remaining doors and
replan after every failure, except `react`, which picks the best key for one door.
"""
import math, random
import numpy as np
from scipy.optimize import linear_sum_assignment

K, NEAR, DEEP = 14, 5, 5
C = NEAR + DEEP
DULL = 8                    # only in the trivia variant: colours no final task needs
JAM = .5
A0, B0 = .3, 1.7            # prior belief about an untried pair: 15% likely to work
RULE = {3: (.6, .8), 6: (.7, .9), 10: (.8, .9)}
W = dict(units=30_000, weak=2, jam=JAM, trivia=False, pextra=1, cup=2,
         kappa=.5, q=.25, window=10, cs=0., need=6, gap=True, by="nar", trial=17, spare=0)


def draw_row(r, weak):
    k = r.sample(range(K), 2 + weak); q = [0.] * K
    q[k[0]] = q[k[1]] = .98
    for x in k[2:]: q[x] = r.uniform(.5, .8)
    return q


class World:
    def __init__(self, seed, p):
        r = random.Random(seed * 7919 + 11); n = C + (DULL if p["trivia"] else 0)
        self.a = [draw_row(r, p["weak"]) for _ in range(n)]; self.b = [x[:] for x in self.a]
        for lo, hi in ((0, NEAR), (NEAR, C), (C, n)):
            for j in r.sample(range(lo, hi), (hi - lo) // 2): self.b[j] = draw_row(r, p["weak"])
        self.n = n; self.cups = list(range(NEAR, n))


class Task:
    """dc: colour of door k. kc, kr: colour and room of every key. cu: cupboards (room, colour, distance)."""
    def __init__(self, r, w, d, truth, extra=0, cup=0):
        self.d = d; kc, kr = [], []
        self.dc = [r.randrange(NEAR) if k < 3 or r.random() < .3 else r.randrange(NEAR, C) for k in range(d)]
        for k, j in enumerate(self.dc): kc.append(r.choice([i for i in range(K) if truth[j][i] > .9])); kr.append(r.randint(0, k))
        for room in range(d):
            for _ in range(extra): kc.append(r.randrange(K)); kr.append(room)
        o = r.sample(range(len(kc)), len(kc))             # shuffled, so that key order says nothing
        self.kc = np.array([kc[x] for x in o]); self.kr = np.array([kr[x] for x in o]); self.dcn = np.array(self.dc)
        self.cu = [(room, r.choice(w.cups), r.randint(4, 30)) for room in range(d) for _ in range(cup)]


def plan(t, k0, used, cost):
    """Cheapest assignment of keys to doors k0.. ; cost[door colour][key colour]. Returns first key, cells."""
    ks = np.flatnonzero(~used); ds = np.arange(k0, t.d)
    c = np.where(t.kr[ks][None, :] <= ds[:, None], cost[t.dcn[k0:, None], t.kc[ks][None, :]], 60.)
    if len(ks) < len(ds): c = np.hstack([c, np.full((len(ds), len(ds) - len(ks)), 60.)])
    a, b = linear_sum_assignment(c); x = b[0]
    return (int(ks[x]) if x < len(ks) and c[0, x] < 59 else None), c.size


def costs(rate): return -np.log(np.maximum(rate, 1e-9))


def solve(t, truth, rate, cost, r, how, jam):
    """Returns solved, operators tried, operators failed."""
    used = np.zeros(len(t.kc), bool); k = tries = fails = 0
    while k < t.d:
        if how == "plan": x = plan(t, k, used, cost)[0]
        else:
            o = [(rate[t.dc[k]][t.kc[i]], r.random(), i) for i in range(len(t.kc)) if not used[i] and t.kr[i] <= k]
            x = max(o)[2] if o else None
        if x is None or rate[t.dc[k]][t.kc[x]] <= 0: return 0, tries, fails
        used[x] = True; tries += 1
        if r.random() < truth[t.dc[k]][t.kc[x]]: k += 1
        else:
            fails += 1
            if r.random() < jam: return 0, tries, fails
    return 1, tries, fails


def sure(s, f, need):
    """Belief (flat prior) that the rate exceeds lb is at least conf."""
    lb, conf = RULE[need]; n = s + f + 1
    return sum(math.comb(n, i) * lb ** i * (1 - lb) ** (n - i) for i in range(s + 1)) >= conf


class Mind:
    def __init__(self, n, window):
        self.h = [[[] for _ in range(K)] for _ in range(n)]; self.wn = window
        self.rate = np.full((n, K), A0 / (A0 + B0)); self.wins = np.zeros((n, K)); self.nar = np.zeros((n, K))
        self.nar[:] = self.narrow(A0, B0)

    @staticmethod
    def narrow(a, b):
        """Expected drop in the belief's standard deviation from one more trial."""
        m = a + b; return math.sqrt(a * b / (m * m * (m + 1))) * (1 - math.sqrt(m / (m + 1)))

    def note(self, j, i, ok):
        h = self.h[j][i]; old = self.rate[j, i]; h.append(ok); self.wins[j, i] += ok
        if len(h) >= 5 and h[-1] == h[-2] and abs(ok - old) > .5: del h[:-2]      # the rule seems to have changed
        del h[:-self.wn]; a, b = A0 + sum(h), B0 + len(h) - sum(h)
        self.rate[j, i] = a / (a + b); self.nar[j, i] = self.narrow(a, b)


def train(seed, kind, over):
    p = dict(W, **over); w = World(seed, p); r = random.Random(seed * 613 + 3); tr = random.Random(seed * 101 + 9)
    m = Mind(w.n, p["window"]); units = stray_u = bench_u = 0.; U = p["units"]
    ever = np.zeros((w.n, K), bool)                      # has worked at least once since last rejection
    cert, trial, since = {}, {}, {}                      # certificate -> date; fresh trials; failures since certified
    avg = None; info = dict(strays=0, trials=0, granted=0)
    now = lambda: w.a if units < U / 2 else w.b

    def note(j, i, ok):
        m.note(j, i, ok)
        if ok: ever[j, i] = True
        if (j, i) in cert:
            if ok: cert[j, i] = units; since[j, i] = 0
            else:
                since[j, i] += 1
                if since[j, i] >= 2: del cert[j, i]; trial[j, i] = (0, 0)

    def bench():
        """One bench trial. Returns False if nothing is left to test."""
        nonlocal units, bench_u
        if kind == "checked":
            old = [x for x, u in cert.items() if units - u > U / 5]
            if old: j, i = min(old, key=cert.get)
            else:
                cand = [(int(j), int(i)) for j, i in np.argwhere(ever & (m.rate > .3)) if (j, i) not in cert]
                if not cand: return False
                have = {j for j, _ in cert} if p["gap"] else set()
                # finish what is under test, then gaps, then the most promising
                j, i = max(cand, key=lambda x: (sum(trial.get(x, (0, 0))) > 0, x[0] not in have, m.rate[x]))
        else:
            v = np.where(ever, m.nar * (m.rate if p["by"] == "nar*rate" else 1), -1.)
            j, i = map(int, np.unravel_index(int(np.argmax(v)), v.shape))
            if v[j, i] <= 0: return False
        ok = int(r.random() < now()[j][i]); units += p["trial"]; bench_u += p["trial"]; info["trials"] += 1
        was = (j, i) in cert; note(j, i, ok)
        if kind == "checked" and not was:
            s, f = trial.get((j, i), (0, 0)); s += ok; f += 1 - ok; trial[j, i] = (s, f)
            if sure(s, f, p["need"]): cert[j, i] = units; since[j, i] = 0; trial[j, i] = (0, 0); info["granted"] += 1
            elif f >= 3 or s + f >= 25: trial[j, i] = (0, 0); ever[j, i] = False
        return True

    while units < U:
        t = Task(tr, w, tr.randint(1, 3), now(), p["pextra"], p["cup"])
        used = np.zeros(len(t.kc), bool); k = 0; jam = False; tried = set()
        while k < t.d and not jam and units < U:
            while p["cs"] and units < U and bench_u < p["cs"] * units and bench(): pass
            held = [i for i in range(len(t.kc)) if not used[i] and t.kr[i] <= k]
            home, c = plan(t, k, used, costs(m.rate)); units += c
            if stray_u < p["kappa"] * (units - bench_u) and held:
                opt = [(cu[1], i, cu[2], n) for n, cu in enumerate(t.cu) if cu[0] == k and n not in tried for i in held]
                opt += [(t.dc[k], i, 4, -1) for i in held if i != home]
                if opt:
                    s = [(m.nar[o[0], t.kc[o[1]]] / o[2], r.random(), x) for x, o in enumerate(opt)]; top, _, x = max(s)
                    avg = top if avg is None else .98 * avg + .02 * top
                    if top >= p["q"] * avg:
                        j, key, cost, n = opt[x]; i = int(t.kc[key]); ok = int(r.random() < now()[j][i]); note(j, i, ok)
                        used[key] = True; units += cost; stray_u += cost; info["strays"] += 1
                        if n >= 0: tried.add(n)
                        elif ok: k += 1
                        else: jam = r.random() < p["jam"]
                        continue
            if home is None: break
            j, i = t.dc[k], int(t.kc[home]); ok = int(r.random() < now()[j][i]); note(j, i, ok)
            used[home] = True; units += 8
            if ok: k += 1
            else: jam = r.random() < p["jam"]
    m.cert = set(cert); info.update(units=units, stray=stray_u, bench=bench_u, cert=len(cert))
    B = np.array(w.b); good = B[:C] > .9
    info["cert_good"] = int(sum(B[x] > .9 for x in cert if x[0] < C)); info["need_ops"] = int(good.sum())
    return m, w, info


def table(m, how, w=None, p=None, size=20, lam=0., val="one"):
    """The success rates a composer plans with. 0 = it refuses the operator.
    all, library, checked: trusted operators count as 1 (val="one") or as their estimated rate (val="rate");
    the others count as lam times their estimated rate, so lam = 0 means: stop at a gap."""
    if how == "rates": return m.rate
    if how == "truth": return np.array(w.b)
    Z = m.rate * lam
    if how in ("all", "library", "checked"):
        if how == "all": T = np.array([[sum(h) > 0 for h in row] for row in m.h])
        else: T = np.zeros(Z.shape, bool)
        if how == "library": T.flat[[x for x in np.argsort(-m.wins, axis=None, kind="stable")[:size] if m.wins.flat[x]]] = True
        if how == "checked":
            for x in m.cert: T[x] = True
        return np.where(T, 1. if val == "one" else m.rate, Z)
    S = np.array([[sum(h) for h in row] for row in m.h], float); N = np.array([[len(h) for h in row] for row in m.h], float)
    if how == "raw": return np.maximum(S / np.maximum(N, 1), 1e-3)             # wins / tries
    if how == "flat": return np.where(N > 0, (S + 1) / (N + 2), 1e-3)          # as in maze test 2
    if how == "tried": return np.where(N > 0, np.array(w.b), A0 / (A0 + B0))   # diagnosis: perfect checks of every tool tried
    if how == "informed":                              # best bookkeeping: knows how the world draws its rates
        g = np.linspace(.5, .8, 13); q = p["weak"]
        for j in range(Z.shape[0]):
            for i in range(K):
                h = m.h[j][i]; s, f = sum(h), len(h) - sum(h)
                a = 2 * .98 ** s * .02 ** f; b = q * g ** s * (1 - g) ** f / 13; z = (K - 2 - q) * (s == 0)
                Z[j, i] = (a * .98 + (b * g).sum()) / (a + b.sum() + z)
    return Z


def score(w, p, seed, tabs, depths, n):
    """tabs: name -> (table, how). Same tasks and same luck for all. Returns name|depth -> [solved, tried, failed, tasks with a failure, of those solved] sums."""
    B = np.array(w.b); out = {}
    for d in depths:
        tr = random.Random(f"{seed}-eval-{d}"); ts = [Task(tr, w, d, w.b, p["spare"]) for _ in range(n)]
        for lab, (T, how) in tabs.items():
            cost = costs(T); a = [solve(t, B, T, cost, random.Random(f"{seed}-{d}-{x}"), how, p["jam"]) for x, t in enumerate(ts)]
            out[f"{lab}|{d}"] = [sum(x[0] for x in a), sum(x[1] for x in a), sum(x[2] for x in a), sum(x[2] > 0 for x in a), sum(x[0] for x in a if x[2])]
    return out
