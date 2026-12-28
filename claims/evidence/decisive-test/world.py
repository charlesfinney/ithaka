"""Maze test 5: when do trials pay, and does the certificate add anything to them?

World of maze test 4 (a line of locked rooms, single-use keys, no spare keys in
final tasks, half the rules change halfway, practice up to depth 3), plus an
optional situation: every door and cupboard shows one of G situations. With G > 1
half of the good tools fail in exactly one situation. For every door colour and
situation at least one key works.

Compute: one unit = one step walked or one planner cell looked up. A trial costs
`trial` units and can be set up for any tool that has worked at least once, in any
situation.

Agents. All stray for the largest expected narrowing per unit of cost and plan with
the best assignment of keys to doors.
  plain    success rates, blind to the situation; no trials
  ctx      success rates per situation, pulled towards the tool's average; no trials
  bench    the share `cs` of compute goes to trials; no pass/fail label anywhere.
           Placement `by`: narrowing, narrowing x rate, or a quota (the most
           promising tool or cell with fewer than n outcomes)
  checked  the same share goes to certificates. A cell (tool, situation) is certified
           after `need` fresh successes in a row (more after a failure), loses the
           certificate after two failures, and is re-tested after a fifth of the
           budget. Gaps first. Certified cells are trusted first, the rest count
           `lam` times their estimated rate.
With G > 1, bench and checked keep rates per situation; with G = 1 ctx equals plain.
"""
import math, random
import numpy as np
from scipy.optimize import linear_sum_assignment

K, NEAR, DEEP = 14, 5, 5
C = NEAR + DEEP
JAM, FAIL = .5, .05
RULE = {2: (.5, .8), 3: (.6, .8), 6: (.7, .9), 10: (.8, .9)}
FREQ = (.4, .3, .2, .1)
W = dict(units=5000, trial=17, G=1, kappa=.5, q=.5, window=10, p0=.15, s0=2., m=2., cs=0., by="nar", need=3)


def draw(r, G):
    k = r.sample(range(K), 4); q = [[0.] * G for _ in range(K)]
    for x in k[:2]: q[x] = [.98] * G
    for x in k[2:]: q[x] = [r.uniform(.5, .8)] * G
    if G > 1:
        bad = r.sample(range(G), 2)                       # never both good keys in the same situation
        for x, g in zip(k[:2], bad):
            if r.random() < .5: q[x][g] = FAIL
    return q


class World:
    def __init__(self, seed, p):
        r = random.Random(seed * 7919 + 13); self.G = G = p["G"]
        a = [draw(r, G) for _ in range(C)]; b = list(a)
        for lo, hi in ((0, NEAR), (NEAR, C)):
            for j in r.sample(range(lo, hi), (hi - lo) // 2): b[j] = draw(r, G)
        self.a, self.b = np.array(a), np.array(b)         # [door colour][key colour][situation]


class Task:
    def __init__(self, r, w, d, truth, extra=0, cup=0, practice=False):
        self.d = d; kc, kr = [], []; G = w.G
        sit = (lambda: 0) if G == 1 else (lambda: r.choices(range(G), FREQ)[0]) if practice else (lambda: r.randrange(G))
        self.dc = [r.randrange(NEAR) if k < 3 or r.random() < .3 else r.randrange(NEAR, C) for k in range(d)]
        self.dg = [sit() for _ in range(d)]
        for k, j in enumerate(self.dc):
            kc.append(r.choice([i for i in range(K) if truth[j, i, self.dg[k]] > .9])); kr.append(r.randint(0, k))
        for room in range(d):
            for _ in range(extra): kc.append(r.randrange(K)); kr.append(room)
        o = r.sample(range(len(kc)), len(kc))
        self.kc = np.array([kc[x] for x in o]); self.kr = np.array([kr[x] for x in o])
        self.dcn, self.dgn = np.array(self.dc), np.array(self.dg)
        self.cu = [(room, r.randrange(NEAR, C), r.randint(4, 30), sit()) for room in range(d) for _ in range(cup)]


def plan(t, k0, used, cost):
    ks = np.flatnonzero(~used); ds = np.arange(k0, t.d)
    c = np.where(t.kr[ks][None, :] <= ds[:, None], cost[t.dcn[k0:, None], t.kc[ks][None, :], t.dgn[k0:, None]], 60.)
    if len(ks) < len(ds): c = np.hstack([c, np.full((len(ds), len(ds) - len(ks)), 60.)])
    a, b = linear_sum_assignment(c); x = b[0]
    return (int(ks[x]) if x < len(ks) and c[0, x] < 59 else None), c.size


def costs(rate): return -np.log(np.maximum(rate, 1e-9))


def solve(t, truth, rate, cost, r, how):
    """Returns solved, tools tried, tools failed."""
    used = np.zeros(len(t.kc), bool); k = tries = fails = 0
    while k < t.d:
        j, g = t.dc[k], t.dg[k]
        if how == "plan": x = plan(t, k, used, cost)[0]
        else:
            o = [(rate[j, t.kc[i], g], r.random(), i) for i in range(len(t.kc)) if not used[i] and t.kr[i] <= k]
            x = max(o)[2] if o else None
        if x is None or rate[j, t.kc[x], g] <= 0: return 0, tries, fails
        used[x] = True; tries += 1
        if r.random() < truth[j, t.kc[x], g]: k += 1
        else:
            fails += 1
            if r.random() < JAM: return 0, tries, fails
    return 1, tries, fails


def sure(s, f, need):
    lb, conf = RULE[need]; n = s + f + 1
    return sum(math.comb(n, i) * lb ** i * (1 - lb) ** (n - i) for i in range(s + 1)) >= conf


def narrow(a, b): m = a + b; return math.sqrt(a * b / (m * m * (m + 1))) * (1 - math.sqrt(m / (m + 1)))


class Mind:
    def __init__(self, p, aware):
        self.p, self.aware, G = p, aware, p["G"]; self.a0, self.b0 = p["p0"] * p["s0"], (1 - p["p0"]) * p["s0"]
        self.h = [[[] for _ in range(K)] for _ in range(C)]                       # (situation, worked)
        self.rate = np.zeros((C, K, G)); self.nar = np.zeros((C, K, G)); self.cnt = np.zeros((C, K, G)); self.last = np.full((C, K, G), -1e9)
        self.upd(0, 0); self.rate[:] = self.rate[0, 0, 0]; self.nar[:] = self.nar[0, 0, 0]

    def upd(self, j, i):
        h = self.h[j][i]; s = sum(x[1] for x in h); a, b = self.a0 + s, self.b0 + len(h) - s
        if not self.aware: self.rate[j, i] = a / (a + b); self.nar[j, i] = narrow(a, b); self.cnt[j, i] = len(h); return
        m, pr = self.p["m"], a / (a + b)
        for g in range(self.p["G"]):
            v = [x[1] for x in h if x[0] == g]; x, y = m * pr + sum(v), m * (1 - pr) + len(v) - sum(v)
            self.rate[j, i, g] = x / (x + y); self.nar[j, i, g] = narrow(x, y); self.cnt[j, i, g] = len(v)

    def note(self, j, i, g, ok, t):
        h = self.h[j][i]; old = self.rate[j, i, g]; h.append((g, ok))
        # two surprises in a row: the rule seems to have changed. An aware agent wants them in two situations.
        if len(h) >= 5 and h[-1][1] == h[-2][1] and abs(ok - old) > .5 and (not self.aware or h[-1][0] != h[-2][0]): del h[:-2]
        del h[:-self.p["window"] * (self.p["G"] if self.aware else 1)]; self.upd(j, i)
        if self.aware: self.last[j, i, g] = t
        else: self.last[j, i] = t


def train(seed, kind, over):
    p = dict(W, **over); G = p["G"]; w = World(seed, p); r = random.Random(seed * 613 + 3); tr = random.Random(seed * 101 + 9)
    m = Mind(p, G > 1 and kind != "plain"); U = p["units"]; units = stray_u = bench_u = 0.
    ever = np.zeros((C, K), bool); cert, trial, since, out = {}, {}, {}, set(); avg = None; info = dict(strays=0, trials=0)
    now = lambda: w.a if units < U / 2 else w.b

    def note(j, i, g, ok):
        m.note(j, i, g, ok, units)
        if ok: ever[j, i] = True; out.discard((j, i, g))
        if (j, i, g) in cert:
            if ok: cert[j, i, g] = units; since[j, i, g] = 0
            else:
                since[j, i, g] += 1
                if since[j, i, g] >= 2: del cert[j, i, g]; trial[j, i, g] = (0, 0)

    def pick():
        if kind == "checked":
            old = [x for x, u in cert.items() if units - u > U / 5]
            if old: return min(old, key=cert.get)
            cand = [(int(j), int(i), g) for j, i in np.argwhere(ever) for g in range(G) if (j, i, g) not in cert and (j, i, g) not in out and m.rate[j, i, g] > .3]
            have = {(x[0], x[2]) for x in cert}
            return max(cand, key=lambda x: (sum(trial.get(x, (0, 0))) > 0, (x[0], x[2]) not in have, m.rate[x])) if cand else None
        E = ever[:, :, None]
        if isinstance(p["by"], int):                      # quota
            v = np.where(E & (m.rate > .3) & ((m.cnt < p["by"]) | (units - m.last > U / 5)), m.rate, -1.)
        else: v = np.where(E, m.nar * (m.rate if p["by"] == "nar*rate" else 1), -1.)
        x = np.unravel_index(int(np.argmax(v)), v.shape); return tuple(map(int, x)) if v[x] > 0 else None

    def bench():
        nonlocal units, bench_u
        x = pick()
        if x is None: return False
        ok = int(r.random() < now()[x]); units += p["trial"]; bench_u += p["trial"]; info["trials"] += 1; was = x in cert; note(*x, ok)
        if kind == "checked" and not was:
            s, f = trial.get(x, (0, 0)); s += ok; f += 1 - ok; trial[x] = (s, f)
            if sure(s, f, p["need"]): cert[x] = units; since[x] = 0; trial[x] = (0, 0)
            elif f >= 3 or s + f >= 25: trial[x] = (0, 0); out.add(x)      # rejected until it works again
        return True

    while units < U:
        t = Task(tr, w, tr.randint(1, 3), now(), 1, 2, True); used = np.zeros(len(t.kc), bool); k = 0; jam = False; tried = set()
        while k < t.d and not jam and units < U:
            while p["cs"] and units < U and bench_u < p["cs"] * units and bench(): pass
            held = [i for i in range(len(t.kc)) if not used[i] and t.kr[i] <= k]
            home, c = plan(t, k, used, costs(m.rate)); units += c
            if stray_u < p["kappa"] * (units - bench_u) and held:
                opt = [(cu[1], i, cu[2], n, cu[3]) for n, cu in enumerate(t.cu) if cu[0] == k and n not in tried for i in held]
                opt += [(t.dc[k], i, 4, -1, t.dg[k]) for i in held if i != home]
                if opt:
                    top, _, x = max((m.nar[o[0], t.kc[o[1]], o[4]] / o[2], r.random(), x) for x, o in enumerate(opt))
                    avg = top if avg is None else .98 * avg + .02 * top
                    if top >= p["q"] * avg:
                        j, key, cost, n, g = opt[x]; i = int(t.kc[key]); ok = int(r.random() < now()[j, i, g]); note(j, i, g, ok)
                        used[key] = True; units += cost; stray_u += cost; info["strays"] += 1
                        if n >= 0: tried.add(n)
                        elif ok: k += 1
                        else: jam = r.random() < JAM
                        continue
            if home is None: break
            j, i, g = t.dc[k], int(t.kc[home]), t.dg[k]; ok = int(r.random() < now()[j, i, g]); note(j, i, g, ok); used[home] = True; units += 8
            if ok: k += 1
            else: jam = r.random() < JAM
    m.cert = set(cert)
    info.update(units=units, stray=stray_u, bench=bench_u, cert=len(cert), cert_good=sum(bool(w.b[x] > .9) for x in cert), need_cells=int((w.b > .9).sum()))
    return m, w, info


def certified(m, lam, val):
    """Trusted cells count as 1 or as their estimated rate, the others as lam times their estimated rate."""
    Z = m.rate * lam
    for x in m.cert: Z[x] = 1. if val == "one" else m.rate[x]
    return Z


def tried(m, w):
    n = np.array([[len(h) for h in row] for row in m.h])[:, :, None]; return np.where(n > 0, w.b, m.p["p0"])


def score(w, seed, tabs, depths, n):
    """tabs: name -> (table, how). Same tasks and luck for all. name|depth -> sums of solved, tried, failed."""
    out = {}
    for d in depths:
        tr = random.Random(f"{seed}-eval5-{d}"); ts = [Task(tr, w, d, w.b) for _ in range(n)]
        for lab, (Z, how) in tabs.items():
            c = costs(Z); a = [solve(t, w.b, Z, c, random.Random(f"{seed}-{d}-{x}"), how) for x, t in enumerate(ts)]
            out[f"{lab}|{d}"] = [sum(x[i] for x in a) for i in range(3)]
    return out
