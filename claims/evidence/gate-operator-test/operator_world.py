"""Tests B and C: do certified operators compose better, and does an
availability penalty find better ones?

World. Lockworld: a fresh layout for every task. Rooms of 3x3 cells hang on
`w` parallel chains of `d` locked doors (d = depth, w = width); the task is to
open them all. The key for a door lies behind the previous door of ANY chain,
and every room holds two more random keys. A key is used up when it is tried.
A failed key jams the lock for good half of the time, and the task is lost; so
recovery from an error is possible but rare, the regime Dziri et al. describe.
Rules. 14 key colours x 14 door colours. For each door colour two key colours
work 98% of the time, two work 50-80%, ten never. Halfway through training half
of the door colours get new rules. Colours are Zipf-distributed in training.
Operator. "Fetch a key of colour i and open a door of colour j", found by the
agent in its own successful trials. The segmentation (one opened door = one
operator) is given by hand; which operators exist and hold is learned.
Units. One unit = one step, or one cell or search node looked up. Every trainee
gets the same number of units, certification trials included. Every composer
gets the same cap of units per plan.
Trainees (all practise on d<=3, w<=2):
  planetes   home = best estimated feasible move; 15% of units fund strays to the
             feasible move with the highest learning progress; `cs` of units
             fund certification trials
  + avail    stray score = learning progress - eta * availability, availability =
             how often the agent's own home policy picks the move (a familiarity
             penalty in the style of Alien Science; own habits, not a community)
  + count    stray score = learning progress / sqrt(1 + times tried)
Certificate: at least 95% posterior belief (flat prior) in a success rate above
0.9, on dedicated trials; re-tested in rotation, withdrawn when it fails.
Composers (search over operator sequences, replanning after every failure):
  certified  certified operators only, shortest route first
  all        every operator that ever worked, shortest first
  library    the most used operators, same number as are certified
  estimate   every operator, highest product of estimated success rates
  react      no composition: best estimated feasible move, one at a time
  ownmap     breadth-first search over primitive moves with the learned rules
  oracle     like estimate, with the true success rates
"""
import heapq, math, random
from collections import deque

C = 14
JAM = .5
EXTRA = 2
MAP_MIN = .85  # ownmap uses a rule once its estimated success rate passes this
LIB = 1.5      # library size as a multiple of the certified count
BASE = dict(units=200_000, kappa=.15, cs=.3, eta=0., count=False, theta=.05, window=30, cap=10_000)


def zipf(): return [1 / (i + 1) for i in range(C)]


def draw_row(r):
    k = r.sample(range(C), 4); q = [0.] * C
    q[k[0]] = q[k[1]] = .98
    q[k[2]], q[k[3]] = r.uniform(.5, .8), r.uniform(.5, .8)
    return q


def make_rules(seed):
    r = random.Random(seed * 31 + 7)
    a = [draw_row(r) for _ in range(C)]                    # a[door][key]
    b = [row[:] for row in a]
    for j in r.sample(range(C), C // 2): b[j] = draw_row(r)
    perm = [r.sample(range(C), C), r.sample(range(C), C)]  # which colours are common
    return a, b, perm


class Task:
    def __init__(self, r, rules, d, w, wk, wd):
        cols = range(C); self.d, self.w = d, w
        self.nd = d * w; self.nr = self.nd + 1
        # door e = (chain b, level k); it joins room par[e] to room e+1
        self.par = [0 if k == 0 else b * d + k for b in range(w) for k in range(d)]
        self.dc = r.choices(cols, wd, k=self.nd)
        self.a = [0] * self.nd
        for room in range(self.nr):
            es = [e for e in range(self.nd) if self.par[e] == room]
            for e, c in zip(es, r.sample(range(9), len(es))): self.a[e] = room * 9 + c
        self.b = [(e + 1) * 9 + r.randrange(9) for e in range(self.nd)]
        self.kc, self.kp = [], []
        for e in range(self.nd):
            k = e % d
            room = 0 if k == 0 else r.randrange(w) * d + k
            good = [i for i in cols if rules[self.dc[e]][i] > .9]
            self.kc.append(r.choices(good, [wk[i] for i in good])[0]); self.kp.append(room * 9 + r.randrange(9))
        for room in list(range(self.nr)) * EXTRA:
            self.kc.append(r.choices(cols, wk)[0]); self.kp.append(room * 9 + r.randrange(9))
        self.nk = len(self.kc); self.start = 4
        self.adj = [[] for _ in range(self.nr * 9)]
        for c in range(self.nr * 9):
            x, y = c % 9 % 3, c % 9 // 3
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= x + dx < 3 and 0 <= y + dy < 3: self.adj[c].append((c // 9 * 9 + (y + dy) * 3 + x + dx, -1))
        for e in range(self.nd):
            self.adj[self.a[e]].append((self.b[e], e)); self.adj[self.b[e]].append((self.a[e], e))
        self.D = {}
        self.kr = [p // 9 for p in self.kp]

    def dist(self, s):
        """Steps with all doors open; exact for reachable cells, as rooms form a tree."""
        if s not in self.D:
            d = {s: 0}; q = deque([s])
            while q:
                c = q.popleft()
                for n, _ in self.adj[c]:
                    if n not in d: d[n] = d[c] + 1; q.append(n)
            self.D[s] = d
        return self.D[s]

    def rooms(self, op):
        return [0] + [e + 1 for e in range(self.nd) if op >> e & 1]

    def moves(self, op, used):
        rs = set(self.rooms(op))
        ds = [e for e in range(self.nd) if not op >> e & 1 and self.par[e] in rs]
        ks = [i for i in range(self.nk) if not used >> i & 1 and self.kr[i] in rs]
        return ds, ks


def plan_ops(t, st, score, cap):
    """Dijkstra over operator sequences. score[door][key] -> success rate or 0."""
    pos, op, used = st; full = (1 << t.nd) - 1
    pq = [(0., 0, pos, op, used, None)]; best = {}; n = 0; units = 0; top = None
    while pq:
        c, _, pos, op, used, trail = heapq.heappop(pq)
        if (pos, op, used) in best: continue
        best[(pos, op, used)] = 1
        done = bin(op).count("1")
        if top is None or done > top[0]: top = (done, trail)
        if op == full: break
        units += 9 * (done + 1)
        if units > cap: break
        ds, ks = t.moves(op, used); D = t.dist(pos); seen = {}
        for e in ds:
            row = score[t.dc[e]]
            for k in ks:
                p = row[t.kc[k]]
                if p <= 0: continue
                L = D[t.kp[k]] + t.dist(t.kp[k])[t.a[e]] + 1
                n += 1
                heapq.heappush(pq, (c - math.log(p) + 1e-4 * L, n, t.a[e], op | 1 << e, used | 1 << k, (k, e, trail)))
    out = []; tr = top[1]
    while tr: out.append((tr[0], tr[1])); tr = tr[2]
    return out[::-1], units


def plan_map(t, st, score, cap):
    """Breadth-first search over primitive moves; keys are picked up in passing."""
    pos, op, used = st; full = (1 << t.nd) - 1
    at = {}
    for k, p in enumerate(t.kp): at.setdefault(p, []).append(k)
    door = {}
    for e in range(t.nd): door.setdefault(t.a[e], []).append(e)
    held = 0
    s0 = (pos, op, used, held); q = deque([(s0, None)]); seen = {s0}; n = 0; top = (bin(op).count("1"), None); base = top[0]
    lvl = {0: base}
    while q:
        (pos, op, used, held), tr = q.popleft(); n += 1
        if n > cap: break
        cnt = bin(op).count("1")
        if cnt > top[0]: top = (cnt, tr)
        if op == full: break
        out = []
        for c, e in t.adj[pos]:
            if e >= 0 and not op >> e & 1: continue
            h = held
            for k in at.get(c, ()):
                if not used >> k & 1: h |= 1 << k
            out.append(((c, op, used, h), tr))
        if held == 0 and pos in at:
            h = 0
            for k in at[pos]:
                if not used >> k & 1: h |= 1 << k
            if h: out.append(((pos, op, used, h), tr))
        for e in door.get(pos, ()):
            if op >> e & 1: continue
            tried = set()
            for k in range(t.nk):
                if held >> k & 1 and t.kc[k] not in tried and score[t.dc[e]][t.kc[k]] >= MAP_MIN:
                    tried.add(t.kc[k])
                    out.append(((pos, op | 1 << e, used | 1 << k, held & ~(1 << k)), (k, e, tr)))
        for s, w in out:
            if s not in seen: seen.add(s); q.append((s, w))
    out = []; tr = top[1]
    while tr: out.append((tr[0], tr[1])); tr = tr[2]
    return out[::-1], n


def solve(t, truth, mode, score, cap, r):
    """Returns solved, doors opened, operators tried, operators failed, failures recovered."""
    st = (t.start, 0, 0); full = (1 << t.nd) - 1; plan = []; tries = fails = 0
    while st[1] != full:
        if not plan:
            if mode == "react":
                ds, ks = t.moves(st[1], st[2])
                o = [(score[t.dc[e]][t.kc[k]], r.random(), k, e) for e in ds for k in ks]
                o = [x for x in o if x[0] > 0]
                plan = [max(o)[2:]] if o else []
            else:
                plan, _ = (plan_map if mode == "ownmap" else plan_ops)(t, st, score, cap)
            if not plan: break
        k, e = plan.pop(0); tries += 1
        ok = r.random() < truth[t.dc[e]][t.kc[k]]
        st = (t.a[e], st[1] | (1 << e if ok else 0), st[2] | 1 << k)
        if not ok:
            fails += 1; plan = []
            if r.random() < JAM: break
    return st[1] == full, tries, fails


def upper_ok(s, f, lb=.9, conf=.95):
    """P(rate > lb | s successes, f failures, flat prior) >= conf."""
    n = s + f + 1
    return sum(math.comb(n, i) * lb ** i * (1 - lb) ** (n - i) for i in range(s + 1)) >= conf


def train(seed, over):
    p = dict(BASE); p.update(over)
    ra, rb, perm = make_rules(seed)
    r = random.Random(seed * 613 + 3); tr = random.Random(seed * 101 + 9)
    z = zipf(); wk = [0] * C; wd = [0] * C
    for i in range(C): wk[perm[0][i]] = z[i]; wd[perm[1][i]] = z[i]
    out = [[[] for _ in range(C)] for _ in range(C)]       # recent outcomes [door][key]
    err = [[[] for _ in range(C)] for _ in range(C)]
    ever = [[0] * C for _ in range(C)]; tried = [[0] * C for _ in range(C)]
    habit = [[0.] * C for _ in range(C)]; nh = 0.
    cert = {}; trial = {}; units = strays_u = cert_u = 0.; cost_n = 1; cost_s = 40.
    def rate(j, i):
        o = out[j][i]; return (sum(o) + 1) / (len(o) + 2)
    def note(j, i, ok):
        h = err[j][i]; h.append(abs(ok - rate(j, i))); del h[:-6]
        out[j][i].append(ok); del out[j][i][:-p["window"]]; tried[j][i] += 1; ever[j][i] += ok
    def lp(j, i):
        h = [1.] * (6 - len(err[j][i])) + err[j][i]; return max(0., sum(h[:3]) / 3 - sum(h[3:]) / 3)
    def practise(j, i, n):
        nonlocal units, cert_u
        s, f = trial.get((j, i), (0, 0)); R = ra if units < p["units"] / 2 else rb
        for _ in range(n):
            ok = int(r.random() < R[j][i]); s += ok; f += 1 - ok; note(j, i, ok)
            units += cost_s / cost_n; cert_u += cost_s / cost_n
        trial[(j, i)] = (s, f)
    def certify():
        """Spend the certification share: new candidates first, then rotating re-tests."""
        while cert_u < p["cs"] * units:
            cand = [(j, i) for j in range(C) for i in range(C) if ever[j][i] and (j, i) not in cert and rate(j, i) > .75]
            if cand:
                x = max(cand, key=lambda x: (rate(*x), ever[x[0]][x[1]]))
                practise(*x, 5); s, f = trial[x]
                if upper_ok(s, f): cert[x] = units; trial[x] = (0, 0)
                elif f >= 4 or s + f >= 80: trial[x] = (0, 0); ever[x[0]][x[1]] = 0
            elif cert:
                x = min(cert, key=cert.get); practise(*x, 5); cert[x] = units
                s, f = trial[x]
                if f >= 3: del cert[x]; trial[x] = (0, 0)
                elif s + f >= 40: trial[x] = (0, 0)
            else: break
    while units < p["units"]:
        R = ra if units < p["units"] / 2 else rb
        t = Task(tr, R, tr.randint(1, 3), tr.randint(1, 2), wk, wd)
        pos, op, used = t.start, 0, 0
        while op != (1 << t.nd) - 1 and units < p["units"]:
            ds, ks = t.moves(op, used)
            mv = {(t.dc[e], t.kc[k]): (k, e) for e in ds for k in ks}
            if not mv: break
            home = max(mv, key=lambda x: (rate(*x), r.random()))
            nh = .999 * nh + 1
            for j in range(C):
                for i in range(C): habit[j][i] *= .999
            habit[home[0]][home[1]] += 1; x = home
            if strays_u < p["kappa"] * units:
                top = max(habit[a][b] for a in range(C) for b in range(C))
                sc = {m: lp(*m) - p["eta"] * habit[m[0]][m[1]] / top for m in mv}
                if p["count"]: sc = {m: lp(*m) / math.sqrt(1 + tried[m[0]][m[1]]) for m in mv}
                y = max(sc, key=lambda m: (sc[m], r.random()))
                if lp(*y) > p["theta"]: x = y
            k, e = mv[x]
            c = t.dist(pos)[t.kp[k]] + t.dist(t.kp[k])[t.a[e]] + 1 + 9 * len(t.rooms(op))
            units += c; cost_s += c; cost_n += 1
            if x != home: strays_u += c
            ok = int(r.random() < R[x[0]][x[1]]); note(x[0], x[1], ok)
            pos = t.a[e]; used |= 1 << k; op |= ok << e; jam = not ok and r.random() < JAM
            if p["cs"]: certify()
            if jam: break
    est = [[rate(j, i) if tried[j][i] else 0. for i in range(C)] for j in range(C)]
    everw = [[1. if ever[j][i] else 0. for i in range(C)] for j in range(C)]
    top = max(max(h) for h in habit)
    return dict(est=est, ever=everw, uses=ever, cert=set(cert), truth=rb, wk=wk, wd=wd,
                habit=[[h / top for h in row] for row in habit],
                n_tried=sum(x > 0 for row in tried for x in row))


def scores(kn, mode):
    Z = [[0.] * C for _ in range(C)]
    if mode == "certified":
        for j, i in kn["cert"]: Z[j][i] = 1.
        return Z
    if mode == "all": return kn["ever"]
    if mode == "library":
        n = max(1, round(LIB * kn.get("lib_n", 20)))
        for u, j, i in sorted(((kn["uses"][j][i], j, i) for j in range(C) for i in range(C)), reverse=True)[:n]:
            if u: Z[j][i] = 1.
        return Z
    if mode == "oracle": return kn["truth"]
    return kn["est"]
