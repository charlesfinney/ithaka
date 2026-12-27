"""Test A: does the overload gate help when overspending really hurts?

World. Every seed draws its own 15x15 maze with loops, its own start and goal,
and its own marsh (random patches, 20% of open cells, visible terrain). Halfway
through life one cell on the shortest route is walled off; a longer route stays.
Energy. One reserve pays for every step, home or stray. A step costs 1. A marsh
step costs `mire` with probability 0.2. Income arrives daily, the reserve has a
cap. If the reserve hits zero the agent collapses: the day scores 0 and it loses
the next `down` days. Life starts with `child` free days (no energy, no strays,
10% random moves, identical for every agent), so everyone knows a way home. All agents live under the same rules.
Agents. The Dyna-Q learner of the pilot (../pilot/ithaka_maze.py). All Planetes
variants share learning-progress strays, patience (20 steps) and the 15% stray
allowance, counted in steps. They differ ONLY in the rule that stops a stray:
  off    no rule
  gate   Ithaka: split-conformal upper bounds (level 1-delta) on the cost of the
         next step, of a whole stray and of the trip home must fit the reserve
  mean   the same rule with plain averages instead of certified bounds
  light  a fuel light: no straying below a fixed share x of the reserve cap
Plain agents: greedy, egreedy, and egreedy_light (random moves stop at the light).
Performance of a day = 1 - steps/150 if the goal is reached, else 0.
"""
import math, random

N = 15
DIRS = [(-1, 0), (0, 1), (1, 0), (0, -1)]
BASE = dict(T=300, H=150, n_plan=10, lr=.5, ge=.97, gi=.95, theta=.1, kappa=.15,
            acct_cap=3., b=.001, w=3, income=80., cap=320., down=3, mire=30., old=False, child=30,
            p_mire=.2, marsh=.2, delta=.02, x=.9)


def bfs(open_, src):
    d = {src: 0}; q = [src]
    for s in q:
        for dr, dc in DIRS:
            t = (s[0] + dr, s[1] + dc)
            if t in open_ and t not in d:
                d[t] = d[s] + 1; q.append(t)
    return d


def pilot_maze():
    c = {(1, j) for j in range(1, 14)} | {(i, 1) for i in range(1, 10)} | {(i, 13) for i in range(1, 10)}
    c |= {(2, 7), (3, 7), (5, 10), (5, 11), (5, 12), (7, 2), (7, 3), (7, 4)}
    return c | {(i, j) for i in range(10, 14) for j in range(1, 14)}


def make_world(seed, marsh_share, old=False):
    """old=True: the pilot's hand-built maze, with a fresh random marsh per seed."""
    r = random.Random(seed * 9176 + 11)
    while True:
        if old:
            cells, S, G = pilot_maze(), (7, 1), (1, 13); cl = sorted(cells)
            d = {G: 18}; opts = [((1, 12), 24)]; break
        cells = {(1, 1)}; st = [(1, 1)]
        while st:
            c = st[-1]
            nb = [(c[0] + 2 * a, c[1] + 2 * b, c[0] + a, c[1] + b) for a, b in DIRS]
            nb = [n for n in nb if 0 < n[0] < N - 1 and 0 < n[1] < N - 1 and (n[0], n[1]) not in cells]
            if not nb: st.pop(); continue
            n = r.choice(nb); cells |= {(n[0], n[1]), (n[2], n[3])}; st.append((n[0], n[1]))
        walls = [(i, j) for i in range(1, N - 1) for j in range(1, N - 1)
                 if (i, j) not in cells and (i + j) % 2 == 1]
        cells |= set(r.sample(walls, 12))
        cl = sorted(cells)
        S, G = r.sample(cl, 2)
        d = bfs(cells, S)
        if not 14 <= d[G] <= 26: continue
        dg = bfs(cells, G); path = [S]
        while path[-1] != G:
            c = path[-1]
            path.append(r.choice([(c[0] + a, c[1] + b) for a, b in DIRS
                                  if dg.get((c[0] + a, c[1] + b), 999) == dg[c] - 1]))
        opts = []
        for b in path[2:-1]:
            d2 = bfs(cells - {b}, S).get(G)
            if d2 is not None and d[G] + 4 <= d2 <= 40: opts.append((b, d2))
        if opts: break
    block, opt2 = r.choice(opts)
    marsh = set(); goal_n = int(marsh_share * len(cells))
    while len(marsh) < goal_n:                       # patches of about 4 cells
        c = r.choice(cl)
        for _ in range(4):
            if c not in (S, G) and len(marsh) < goal_n: marsh.add(c)
            c = r.choice([t for t in ((c[0] + a, c[1] + b) for a, b in DIRS) if t in cells])
    return cells, S, G, block, marsh, d[G], opt2


def upper(v, delta):
    """Split-conformal upper bound; the largest value seen if the sample is too small."""
    v = sorted(v); k = math.ceil((len(v) + 1) * (1 - delta))
    return v[min(k, len(v)) - 1]


def run(job):
    agent, seed, over = job
    p = dict(BASE); p.update(over)
    cells, S, G, block, marsh, opt1, opt2 = make_world(seed, p["marsh"], p["old"])
    rnd = random.Random(seed * 1000003 + 5); cost_rnd = random.Random(seed * 77 + 1)
    idx = {c: i for i, c in enumerate(sorted(cells))}; n = len(idx)
    def table(op):
        t = [[i] * 4 for i in range(n)]
        for c, i in idx.items():
            if c in op:
                for a, (x, y) in enumerate(DIRS):
                    q = (c[0] + x, c[1] + y)
                    if q in op: t[i][a] = idx[q]
        return t
    nx = [table(cells), table(cells - {block})]
    wet = [False] * n
    for c in marsh: wet[idx[c]] = True
    s0, g = idx[S], idx[G]
    T, H, w, b, lr = p["T"], p["H"], p["w"], p["b"], p["lr"]
    L = round(1 / (1 - p["gi"]))
    plan = agent.startswith("planetes"); rule = agent.split("_")[1] if plan else None
    Qe = [[0.] * 4 for _ in range(n)]; Qi = [[1.] * 4 for _ in range(n)]
    mod = [[-1] * 4 for _ in range(n)]; cnt = [[{} for _ in range(4)] for _ in range(n)]
    hist = [[[] for _ in range(4)] for _ in range(n)]; sig = [[0.] * 4 for _ in range(n)]
    seen = []; terr = {True: [], False: []}; trips = []; strays = []
    def am(v):
        m = max(v); k = [i for i in range(4) if v[i] >= m - 1e-12]
        return k[0] if len(k) == 1 else rnd.choice(k)
    def backup(s, a):
        s2 = mod[s][a]
        if s2 == g:
            Qe[s][a] += lr * (1 - Qe[s][a])
            if plan: Qi[s][a] += lr * (sig[s][a] - Qi[s][a])
        else:
            Qe[s][a] += lr * (p["ge"] * max(Qe[s2]) - Qe[s][a])
            if plan: Qi[s][a] += lr * (sig[s][a] + p["gi"] * max(Qi[s2]) - Qi[s][a])
    est = (lambda v: upper(v, p["delta"])) if rule == "gate" else (lambda v: sum(v) / len(v))
    def closed(s, a, res, launching):
        """True = the rule forbids (further) straying."""
        if rule == "off": return False
        if rule == "light": return res < p["x"] * p["cap"]
        t = mod[s][a]; t = s if t < 0 else t          # terrain ahead, if known
        obs = terr[wet[t]]
        need = est(obs) if obs else 1.
        if trips: need += est(trips)
        if launching: need = max(need, (est(strays) if len(strays) >= 5 else L) + (est(trips) if trips else 0))
        return res < need
    res = p["cap"]; inc = p["kappa"] * H; acct = inc
    perf = []; collapses = 0; stray_steps = 0; failed = 0; launched = 0; stops = 0; down = 0
    for ep in range(-p["child"], T):
        nxt = nx[ep >= T // 2]; kid = ep < 0
        if down:
            down -= 1; perf.append(0.)
            if down == 0: res = p["cap"] / 2
            continue
        if not kid: res = min(p["cap"], res + p["income"]); acct = min(p["acct_cap"] * inc, acct + inc)
        s = s0; steps = 0; stray = False; k = 0; sc = 0.; home = 0.; done = dead = False
        while steps < (1000 if kid else H):
            q = Qe[s]; a = None
            if plan and not kid:
                ai = am(Qi[s])
                if not stray and Qi[s][ai] > p["theta"] and acct >= L:
                    if closed(s, ai, res, True): stops += 1
                    else: stray = True; k = 0; sc = 0.; launched += 1
                elif stray:
                    shut = closed(s, ai, res, False); stops += shut
                    if k >= L or acct < 1 or Qi[s][ai] <= p["theta"] or shut:
                        stray = False; strays.append(sc); del strays[:-50]
                if stray: a = ai; k += 1; acct -= 1; stray_steps += 1
            if a is None:
                eps = .1 if kid or agent.startswith("egreedy") else .01
                if agent == "egreedy_light" and not kid and res < p["x"] * p["cap"]: eps = .01
                a = rnd.randrange(4) if rnd.random() < eps else am(q)
            s2 = nxt[s][a]
            mired = wet[s2] and cost_rnd.random() < p["p_mire"]
            c = p["mire"] if mired else 1.
            d = (a if s2 != s else 4, mired); cc = cnt[s][a]; m = sum(cc.values())
            e = 1 - (cc.get(d, 0) + b) / (m + 10 * b)
            cc[d] = cc.get(d, 0) + 1
            if m == 0: seen.append((s, a))
            h = hist[s][a]; h.append(e); del h[:-2 * w]
            pad = [1.] * (2 * w - len(h)) + h
            sig[s][a] = max(0., sum(pad[:w]) / w - sum(pad[w:]) / w)
            mod[s][a] = s2; terr[wet[s2]].append(c); del terr[wet[s2]][:-100]
            backup(s, a)
            for _ in range(p["n_plan"]): backup(*seen[rnd.randrange(len(seen))])
            steps += 1; s = s2
            if not kid: res -= c
            if stray: sc += c
            else: home += c
            if s == g: done = True; break
            if res <= 0: dead = True; break
        if stray: strays.append(sc); del strays[:-50]
        if done: trips.append(home); del trips[:-20]
        if dead: collapses += 1; failed += k > 0; down = p["down"]
        if not kid: perf.append(1 - steps / H if done else 0.)
    h = T // 2; goal = .9 * (1 - opt2 / H); rec = h
    for e in range(4, h):
        if sum(perf[h + e - 4:h + e + 1]) / 5 >= goal: rec = e + 1; break
    return dict(agent=agent, seed=seed, over=over, total=sum(perf), pre=sum(perf[:h]), post=sum(perf[h:]),
                collapses=collapses, failed=failed, launched=launched, stops=stops,
                stray_steps=stray_steps, rec=rec)
