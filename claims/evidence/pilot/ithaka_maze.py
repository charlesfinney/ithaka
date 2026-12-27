#!/usr/bin/env python3
"""
ithaka_maze.py -- a small, honest pilot simulation for the "Ithaka" white paper.

Everything here is a toy: a 15x15 tabular gridworld, Dyna-Q agents, hand-placed
waypoints. The goal is to make the Ithaka vocabulary (Budget, Diffusivity,
Nostos, Planetes, Overload gate, Patience, Trust tiers) concrete and measurable,
not to show that it wins.

ENVIRONMENT
-----------
15x15 maze, start S=(7,1), goal G=(1,13) (row, col; row 0 at top).
  * Route A ("home river"): up the left column, along the top corridor. 18 steps.
  * Route B (side region): down into a 4x13 open room at the bottom, across,
    up the right column. 24 steps. It reaches G in both phases, but in phase 1
    it is never on the greedy path, so a pure exploiter never gets reward there.
  * Dead ends: an alcove (7,2..4) next to the start, a stub (2..3,7) off the top
    corridor and a stub (5,10..12) off the right column.
  * Shift at episode T/2: cell (1,12) becomes a wall. Route A now dead-ends just
    before the goal (the agent finds out at the far end), and route B is the
    only route.
  * Noisy-TV control (condition "tv"): standing on the alcove end (7,4) emits a
    random flicker symbol in {0..K-1} (K=16) each step; elsewhere the flicker
    channel is always 0. Same geometry in the "clean" condition, flicker off.
Reward: +1 on reaching G, 0 otherwise, gamma_ext = 0.97, episode cap H = 150
steps. No step penalty, so zero-initialised Q gives NO implicit optimism: the
greedy agent random-walks (random tie-breaking) until it first finds G, and
then exploits. Performance of an episode = (1 - steps/H) if G reached else 0.

BUDGET (the measured compute unit)
----------------------------------
One unit = one model evaluation: one real environment step OR one simulated
(Dyna planning) transition lookup. Every agent does n_plan=10 planning lookups
per real step, so each real step costs 1 + n_plan = 11 units, for every agent.
All agents get the same allowance (T episodes x H steps x 11 units) and the
same seeds; what differs is how they spend it. We report units spent in total,
on "straying" (uniform definition for all agents: a step whose action was not
in the argmax set of the extrinsic Q table), and units to recover after the
shift. Planetes additionally keeps an explicit stray account (below).

WORLD MODEL, PREDICTION ERROR, DIFFUSIVITY
------------------------------------------
Every agent learns a tabular model: for each (state, action) pair, a
Laplace-smoothed categorical predictor (pseudo-count b=0.01) over the
displacement (5 outcomes) and over the flicker symbol (K outcomes). Before each
real transition is added, we record the held-out residual
    e = 1 - p_hat(observed displacement) * p_hat(observed flicker),
i.e. each residual is scored on a sample the predictor had not yet seen
(split-conformal style: predict, then reveal, then update).
Diffusivity D(s,a) = width of a split-conformal prediction interval on the
residual: with m = min(n, W=6) most recent held-out residuals and alpha=0.2,
D = the ceil((m+1)(1-alpha))-th smallest residual; if n < n_cert=4 or that index
exceeds m, the pair is UNCERTIFIED and D = 1 (maximal width, as specified).
Deterministic cells: D falls to ~0.1 after ~7 visits. Noisy-TV pairs: D stays
~0.95 forever (the flicker cannot be predicted). Unvisited pairs: D = 1.

AGENTS (all Dyna-Q, learning rate 0.5, n_plan=10, same budget, same seeds)
-------------------------------------------------------------------------
1. greedy   : epsilon = 0.01 on Q_ext.  ("pure exploitation")
2. egreedy  : epsilon = 0.10 on Q_ext.  (optional baseline)
3. curiosity: acts on Q_ext + beta * Q_int (epsilon 0.01), where Q_int is
              learned from intrinsic reward = latest prediction error e(s,a)
              (gamma_int = 0.95, Q_int initialised optimistically to q0=1).
              No budget accounting, no overload gate, no patience limit.
              beta = 0.05 was fixed a priori; a sweep {0.01,0.05,0.2} is run.
4. planetes : two tables. NOSTOS (home) = epsilon-0.01 greedy on Q_ext (exactly
              agent 1). PLANETES (stray) = greedy on Q_int, where Q_int is
              learned from intrinsic reward = LEARNING PROGRESS
                LP(s,a) = max(0, mean(e[-2w:-w]) - mean(e[-w:])),  w = 3,
              with missing early residuals padded by 1.0 (prior maximal
              error). LP is the windowed decrease in held-out prediction
              error (Schmidhuber); on pure noise it is ~0. Same q0=1 and
              gamma_int as curiosity, so the two differ only in the signal
              and in the gates.
              A stray is LAUNCHED from home when
                (a) learning progress per unit cost is high enough:
                    max_a Q_int(s,a) / ((1+n_plan) * L) > theta / ((1+n_plan)*L)
                    i.e. max_a Q_int(s,a) > theta (theta = 0.1),
                (b) the chosen pair is not overloaded (see gate), and
                (c) the stray account and the total remaining budget can pay
                    for a full patience-length stray: L * (1+n_plan) units.
              OVERLOAD GATE: abort the stray (return to Nostos) if the next
                stray action's pair is certified (n >= n_cert) with
                D > d_hi = 0.8, or if the next step would overdraw the stray
                account, or if Q_int falls to <= theta.
                INTERPRETIVE CHOICE: uncertified pairs have D = 1 by definition,
                so a gate on raw D would forbid ever entering new territory.
                The gate therefore keys on *measured* extreme diffusivity
                (certified-wide); "moderate" diffusivity is then: not
                certified-extreme and LP > 0 (fully certified pairs, D ~ 0,
                carry LP = 0 and so are never stray targets).
              PATIENCE: gamma_p = 0.95 is both the discount of Q_int and the
                hard stray length cap L = 1/(1-gamma_p) = 20 steps.
              STRAY ACCOUNT: income kappa * H * (1+n_plan) units per episode
                (kappa = 0.15, i.e. 15% of an episode's allowance), capped at
                3 episodes of income. Stray steps are charged to it.

TRUST TIERS AND THE COMPOSITIONALITY PROBE
-----------------------------------------
Operators are learned sub-routes between 12 hand-placed waypoints. Every
training trajectory is cut at consecutive waypoint visits; each loop-erased
segment is a fragment (up to 3 shortest distinct fragments kept per ordered
pair). Tiers:
  tag         : discovered (appeared in a trajectory).
  certificate : in m = 30 independent executions in the CURRENT world (with
                p_slip = 0.1 random-action noise and a closed-loop executor that
                may use the agent's own model to step back onto the fragment),
                the Beta(1+s, 1+f) posterior 5% quantile exceeds 0.9.
                (30/30 -> 0.908 passes; 29/30 fails.)
  native      : certified at the end of phase 1 AND at the end of phase 2.
Probe tasks (all in the post-shift world, after training): visit waypoints in
a new order starting from S (DEPTH d = number of legs, d = 1..8; one S->G run
needs 3 legs) or visit a set of w waypoints in any order and then reach G
(WIDTH w = 1..5, the composer must choose among w! orders). A plan is a chain of
operators found by Dijkstra over the operator graph (Floyd-Warshall for width
orders). Composer modes:
  certified : only certificate/native operators may be composed (Ithaka rule);
  all       : every discovered fragment, shortest first, no trust filter;
  model     : no operators at all -- BFS replanning on the agent's tabular
              world model, which it also repairs online when a transition
              surprises it (the "is this trivially solved by tabular
              planning?" check).
The probe is applied identically to every agent's library; certification
trials are counted separately as probe budget, not training budget.

METRICS
-------
Pre-shift: cumulative performance, units spent, units spent straying.
Post-shift: episodes / env steps / units until the trailing 5-episode mean
performance reaches 90% of the agent's own pre-shift level (mean of last 20
pre-shift episodes); also vs. 90% of the post-shift optimum (1-24/150), which
is not inflated for agents with a poor pre-shift baseline. Censored at T/2 if
never reached. Noisy TV: share of env steps on the TV cell.
Summary statistics: mean +- 95% CI (Student t) across seeds.

Usage:  python ithaka_maze.py [--quick] [--out DIR] [--seeds N] [--procs P]
"""
import argparse
import itertools
import json
import math
import os
import random
import time
from multiprocessing import Pool

import numpy as np

# ------------------------------------------------------------------ maze ----
N = 15
NS = N * N
DR = [(-1, 0), (0, 1), (1, 0), (0, -1)]  # up, right, down, left


def P(r, c):
    return r * N + c


S0 = P(7, 1)
GOAL = P(1, 13)
TV = P(7, 4)
BLOCK = P(1, 12)
K_FLICK = 16


def build_open(phase):
    cells = set()
    cells |= {(1, c) for c in range(1, 14)}
    cells |= {(r, 1) for r in range(1, 10)}
    cells |= {(r, 13) for r in range(1, 10)}
    cells |= {(2, 7), (3, 7), (5, 10), (5, 11), (5, 12), (7, 2), (7, 3), (7, 4)}
    cells |= {(r, c) for r in range(10, 14) for c in range(1, 14)}
    if phase == 2:
        cells.discard((1, 12))
    open_ = [False] * NS
    for (r, c) in cells:
        open_[P(r, c)] = True
    return open_


OPEN = {1: build_open(1), 2: build_open(2)}


def make_next_table(open_):
    nxt = [[s] * 4 for s in range(NS)]
    for s in range(NS):
        if not open_[s]:
            continue
        r, c = divmod(s, N)
        for a, (dr, dc) in enumerate(DR):
            r2, c2 = r + dr, c + dc
            if 0 <= r2 < N and 0 <= c2 < N and open_[P(r2, c2)]:
                nxt[s][a] = P(r2, c2)
    return nxt


NEXT = {1: make_next_table(OPEN[1]), 2: make_next_table(OPEN[2])}


def bfs_dist(nxt, src):
    d = {src: 0}
    q = [src]
    for s in q:
        for a in range(4):
            t = nxt[s][a]
            if t not in d:
                d[t] = d[s] + 1
                q.append(t)
    return d


# waypoints for operators
WAYPOINTS = {
    "S": P(7, 1), "TL": P(1, 1), "TM": P(1, 7), "DE": P(3, 7), "G": P(1, 13),
    "RD": P(5, 10), "RC": P(7, 13), "RL": P(10, 1), "BL": P(13, 1),
    "BM": P(13, 7), "BR": P(13, 13), "AL": P(7, 4),
}
WP_NAMES = list(WAYPOINTS)
WP_OF = {v: k for k, v in WAYPOINTS.items()}

# ------------------------------------------------------------- defaults ----
DEFAULT = dict(
    T=300, H=150, n_plan=10, lr=0.5, gamma_ext=0.97, gamma_int=0.95,
    q0=1.0, eps_greedy=0.01, eps_egreedy=0.10, beta=0.05,
    theta=0.1, d_hi=0.8, kappa=0.15, acct_cap=3.0,
    b_laplace=0.001, W=6, alpha_conf=0.2, n_cert=7, lp_w=3,
    p_slip=0.1, cert_trials=30, cert_lb=0.9, frag_keep=3,
    planetes_signal="lp",
)


# ------------------------------------------------------------ helpers ------
def beta_lower(s, f, q=0.05):
    """q-quantile of Beta(1+s,1+f) via binomial identity + bisection."""
    a, b = s + 1, f + 1
    n = a + b - 1

    def cdf(x):  # P(Beta(a,b) <= x) = P(Bin(n,x) >= a)
        return sum(math.comb(n, k) * x ** k * (1 - x) ** (n - k) for k in range(a, n + 1))

    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if cdf(mid) < q:
            lo = mid
        else:
            hi = mid
    return lo


def loop_erase(seq):
    out, idx = [], {}
    for x in seq:
        if x in idx:
            k = idx[x]
            for y in out[k + 1:]:
                del idx[y]
            out = out[:k + 1]
        else:
            idx[x] = len(out)
            out.append(x)
    return out


def action_between(s, t):
    for a in range(4):
        r, c = divmod(s, N)
        dr, dc = DR[a]
        if P(r + dr, c + dc) == t:
            return a
    return None


# --------------------------------------------------------------- agent -----
def run_agent(job):
    agent, seed, cond, over = job
    p = dict(DEFAULT)
    p.update(over)
    T, H, n_plan = p["T"], p["H"], p["n_plan"]
    unit = 1 + n_plan
    rnd = random.Random(seed * 1000003 + (1 if cond == "tv" else 0))
    tv_on = cond == "tv"
    lr, ge, gi = p["lr"], p["gamma_ext"], p["gamma_int"]
    b, W, ncert, w = p["b_laplace"], p["W"], p["n_cert"], p["lp_w"]
    kconf_alpha = p["alpha_conf"]
    L = int(round(1.0 / (1.0 - gi)))
    use_int = agent in ("curiosity", "planetes")
    eps = p["eps_egreedy"] if agent == "egreedy" else p["eps_greedy"]

    Qe = [[0.0] * 4 for _ in range(NS)]
    Qi = [[p["q0"]] * 4 for _ in range(NS)]
    mnext = [[-1] * 4 for _ in range(NS)]
    nvis = [[0] * 4 for _ in range(NS)]
    pos_cnt = [[[0] * 5 for _ in range(4)] for _ in range(NS)]
    fl_cnt = [[dict() for _ in range(4)] for _ in range(NS)]
    hist = [[[] for _ in range(4)] for _ in range(NS)]
    sig = [[0.0] * 4 for _ in range(NS)]   # intrinsic reward signal per pair
    Dif = [[1.0] * 4 for _ in range(NS)]
    visited = []

    allowance = T * H * unit
    spent = 0
    income = p["kappa"] * H * unit
    account = income
    acct_cap = p["acct_cap"] * income

    def argmax_r(v):
        m = max(v)
        idx = [i for i in range(4) if v[i] >= m - 1e-12]
        return idx[0] if len(idx) == 1 else rnd.choice(idx)

    def observe(s, a, s2, fl):
        n = nvis[s][a]
        d = a if s2 != s else 4
        pp = (pos_cnt[s][a][d] + b) / (n + 5 * b)
        pf = (fl_cnt[s][a].get(fl, 0) + b) / (n + K_FLICK * b)
        e = 1.0 - pp * pf
        pos_cnt[s][a][d] += 1
        fl_cnt[s][a][fl] = fl_cnt[s][a].get(fl, 0) + 1
        if n == 0:
            visited.append((s, a))
        nvis[s][a] = n + 1
        h = hist[s][a]
        h.append(e)
        if len(h) > 2 * max(w, W):
            del h[0]
        # diffusivity: split-conformal quantile on recent held-out residuals
        m = min(n + 1, W)
        kq = math.ceil((m + 1) * (1 - kconf_alpha))
        if n + 1 < ncert or kq > m:
            Dif[s][a] = 1.0
        else:
            Dif[s][a] = sorted(h[-m:])[kq - 1]
        if agent == "curiosity" or (agent == "planetes" and p["planetes_signal"] == "err"):
            sig[s][a] = e
        elif agent == "planetes":
            padded = [1.0] * max(0, 2 * w - len(h)) + h[-2 * w:]
            sig[s][a] = max(0.0, sum(padded[:w]) / w - sum(padded[w:]) / w)
        mnext[s][a] = s2

    def backup(s, a):
        s2 = mnext[s][a]
        if s2 == GOAL:
            Qe[s][a] += lr * (1.0 - Qe[s][a])
            if use_int:
                Qi[s][a] += lr * (sig[s][a] - Qi[s][a])
        else:
            Qe[s][a] += lr * (ge * max(Qe[s2]) - Qe[s][a])
            if use_int:
                Qi[s][a] += lr * (sig[s][a] + gi * max(Qi[s2]) - Qi[s][a])

    def overloaded(s, a):
        return nvis[s][a] >= ncert and Dif[s][a] > p["d_hi"]

    perf, ep_cost, ep_stray_cost, ep_mode_stray_cost, ep_steps = [], [], [], [], []
    tv_steps = [0, 0]
    tot_steps = [0, 0]
    pre_stray_vis = np.zeros(NS)
    post_vis = np.zeros(NS)
    pre_vis = np.zeros(NS)
    aborts = {"patience": 0, "overload_diff": 0, "overdraw": 0, "no_lp": 0, "launch": 0}
    frags = {}  # (wpA, wpB) -> {tuple(path): (len, first_episode)}
    max_legs = 0

    def harvest(traj, ep):
        nonlocal max_legs
        marks = [(t, WP_OF[x]) for t, x in enumerate(traj) if x in WP_OF]
        legs = 0
        last = None
        for (t, nm) in marks:
            if last is not None and nm != last[1]:
                seg = tuple(loop_erase(traj[last[0]:t + 1]))
                key = (last[1], nm)
                d = frags.setdefault(key, {})
                if seg not in d:
                    d[seg] = ep
                    if len(d) > p["frag_keep"]:
                        worst = max(d, key=len)
                        del d[worst]
                legs += 1
            last = (t, nm) if last is None or nm != last[1] else (t, nm)
        max_legs = max(max_legs, legs)

    frag_snapshot_p1 = None
    model_snapshot_p1 = None
    for ep in range(T):
        phase = 1 if ep < T // 2 else 2
        if ep == T // 2:
            frag_snapshot_p1 = {k: dict(v) for k, v in frags.items()}
            model_snapshot_p1 = [row[:] for row in mnext]
        nxt = NEXT[phase]
        account = min(acct_cap, account + income)
        s = S0
        traj = [s]
        mode = "home"
        stray_len = 0
        cost = stray_cost = mode_cost = 0
        steps = 0
        done = False
        while steps < H:
            # ---- action selection
            qe = Qe[s]
            mq = max(qe)
            if agent in ("greedy", "egreedy"):
                a = rnd.randrange(4) if rnd.random() < eps else argmax_r(qe)
            elif agent == "curiosity":
                bq = p["beta"]
                comb = [qe[i] + bq * Qi[s][i] for i in range(4)]
                a = rnd.randrange(4) if rnd.random() < eps else argmax_r(comb)
            else:  # planetes
                if mode == "home":
                    ai = argmax_r(Qi[s])
                    if (Qi[s][ai] > p["theta"] and not overloaded(s, ai)
                            and account >= L * unit and allowance - spent >= L * unit):
                        mode = "stray"
                        stray_len = 0
                        aborts["launch"] += 1
                if mode == "stray":
                    ai = argmax_r(Qi[s])
                    reason = None
                    if stray_len >= L:
                        reason = "patience"
                    elif overloaded(s, ai):
                        reason = "overload_diff"
                    elif account < unit:
                        reason = "overdraw"
                    elif Qi[s][ai] <= p["theta"]:
                        reason = "no_lp"
                    if reason:
                        aborts[reason] += 1
                        mode = "home"
                if mode == "stray":
                    a = ai
                    stray_len += 1
                    account -= unit
                    mode_cost += unit
                else:
                    a = rnd.randrange(4) if rnd.random() < eps else argmax_r(qe)
            nongreedy = qe[a] < mq - 1e-12
            # ---- environment step
            s2 = nxt[s][a]
            fl = rnd.randrange(K_FLICK) if (tv_on and s2 == TV) else 0
            observe(s, a, s2, fl)
            backup(s, a)
            for _ in range(n_plan):
                ps, pa = visited[rnd.randrange(len(visited))]
                backup(ps, pa)
            cost += unit
            spent += unit
            steps += 1
            if nongreedy:
                stray_cost += unit
                if phase == 1:
                    pre_stray_vis[s] += 1
            if phase == 1:
                pre_vis[s2] += 1
            elif ep < T // 2 + 30:
                post_vis[s2] += 1
            tot_steps[phase - 1] += 1
            if s2 == TV:
                tv_steps[phase - 1] += 1
            s = s2
            traj.append(s)
            if s == GOAL:
                done = True
                break
        perf.append((1 - steps / H) if done else 0.0)
        ep_cost.append(cost)
        ep_stray_cost.append(stray_cost)
        ep_mode_stray_cost.append(mode_cost)
        ep_steps.append(steps)
        harvest(traj, ep)

    # ----------------------------------------------- compositional probe ----
    probe = composition_probe(frags, frag_snapshot_p1, mnext, model_snapshot_p1, p, seed)

    return dict(agent=agent, seed=seed, cond=cond, over=over, perf=perf,
                ep_cost=ep_cost, ep_stray_cost=ep_stray_cost,
                ep_mode_stray_cost=ep_mode_stray_cost, ep_steps=ep_steps,
                tv_steps=tv_steps, tot_steps=tot_steps,
                pre_stray_vis=pre_stray_vis.tolist(), post_vis=post_vis.tolist(),
                pre_vis=pre_vis.tolist(), aborts=aborts, probe=probe,
                max_legs=max_legs, n_visited_pairs=len(visited))


# ------------------------------------------------- probe implementation ----
def execute_fragment(path, nxt, model, rnd, p_slip):
    pidx = {x: i for i, x in enumerate(path)}
    pos = path[0]
    goal = path[-1]
    steps = 0
    maxs = 2 * len(path) + 10
    while steps < maxs:
        if pos == goal:
            return True, steps
        if pos in pidx:
            a = action_between(pos, path[pidx[pos] + 1])
        else:
            best, a = -1, None
            for aa in range(4):
                t = model[pos][aa]
                if t in pidx and pidx[t] > best:
                    best, a = pidx[t], aa
            if a is None:
                return False, steps
        if rnd.random() < p_slip:
            a = rnd.randrange(4)
        pos = nxt[pos][a]
        steps += 1
    return pos == goal, steps


def certify(frags, nxt, model, p, rnd):
    """Return dict frag->(certified bool, successes) and steps spent."""
    out, spent = {}, 0
    for key, d in frags.items():
        for path in d:
            s = 0
            for _ in range(p["cert_trials"]):
                ok, st = execute_fragment(list(path), nxt, model, rnd, p["p_slip"])
                s += ok
                spent += st
            f = p["cert_trials"] - s
            out[(key, path)] = (beta_lower(s, f) > p["cert_lb"], s)
    return out, spent


def op_library(frags, allowed):
    """allowed: set of (key, path) or None for all. Return best path per key."""
    lib = {}
    for key, d in frags.items():
        for path in d:
            if allowed is not None and (key, path) not in allowed:
                continue
            if key not in lib or len(path) < len(lib[key]):
                lib[key] = path
    return lib


def lib_shortest(lib):
    names = WP_NAMES
    INF = float("inf")
    dist = {(a, b2): (0 if a == b2 else INF) for a in names for b2 in names}
    nxt_hop = {}
    for (a, b2), path in lib.items():
        c = len(path) - 1
        if c < dist[(a, b2)]:
            dist[(a, b2)] = c
            nxt_hop[(a, b2)] = b2
    for k in names:
        for i in names:
            if dist[(i, k)] == INF:
                continue
            for j in names:
                if dist[(i, k)] + dist[(k, j)] < dist[(i, j)]:
                    dist[(i, j)] = dist[(i, k)] + dist[(k, j)]
                    nxt_hop[(i, j)] = nxt_hop[(i, k)]
    return dist, nxt_hop


def chain(i, j, nxt_hop):
    ops = []
    while i != j:
        h = nxt_hop.get((i, j))
        if h is None:
            return None
        ops.append((i, h))
        i = h
        if len(ops) > 50:
            return None
    return ops


def run_ops_plan(legs_wp, lib, dist, nxt_hop, nxt, model, rnd, p_slip):
    n_ops = 0
    for a, b2 in zip(legs_wp[:-1], legs_wp[1:]):
        ops = chain(a, b2, nxt_hop)
        if ops is None:
            return False, n_ops
        for op in ops:
            ok, _ = execute_fragment(list(lib[op]), nxt, model, rnd, p_slip)
            n_ops += 1
            if not ok:
                return False, n_ops
    return True, n_ops


def model_bfs_next(model, src, dst):
    if src == dst:
        return None
    prev = {src: None}
    q = [src]
    for s in q:
        for a in range(4):
            t = model[s][a]
            if t >= 0 and t not in prev:
                prev[t] = (s, a)
                if t == dst:
                    while prev[t][0] != src:
                        t = prev[t][0]
                    return prev[t][1]
                q.append(t)
    return -1


def run_model_plan(legs_wp, nxt, model, rnd, p_slip, true_d):
    model = [row[:] for row in model]  # private copy, corrected online
    pos = WAYPOINTS[legs_wp[0]]
    for b2 in legs_wp[1:]:
        dst = WAYPOINTS[b2]
        limit = 2 * true_d[pos][dst] + 10
        st = 0
        while pos != dst:
            if st >= limit:
                return False
            a = model_bfs_next(model, pos, dst)
            if a == -1 or a is None:
                return False
            if rnd.random() < p_slip:
                a = rnd.randrange(4)
            new = nxt[pos][a]
            model[pos][a] = new  # tabular planner repairs its model as it goes
            pos = new
            st += 1
    return True


TRUE_D2 = None


def composition_probe(frags, frags_p1, model, model_p1, p, seed):
    global TRUE_D2
    if TRUE_D2 is None:
        TRUE_D2 = {s: bfs_dist(NEXT[2], s) for s in WAYPOINTS.values()}
    rnd = random.Random(seed * 7777 + 13)
    cert2, spent2 = certify(frags, NEXT[2], model, p, rnd)
    cert1, spent1 = ({}, 0)
    if frags_p1:
        cert1, spent1 = certify(frags_p1, NEXT[1], model_p1, p, rnd)
    certified = {k for k, (c, _) in cert2.items() if c}
    native = {k for k in certified if cert1.get(k, (False, 0))[0]}
    n_tag = sum(len(d) for d in frags.values())
    stale = sum(1 for (key, path) in cert2 if BLOCK in path)
    libs = {"certified": op_library(frags, certified), "all": op_library(frags, None)}
    sp = {m: lib_shortest(l) for m, l in libs.items()}
    # task suite: same tasks for every agent with this seed
    trnd = random.Random(seed * 31337 + 5)
    tasks = []
    for d in range(1, 9):
        for _ in range(20):
            seq = ["S"]
            while len(seq) < d + 1:
                c = trnd.choice(WP_NAMES)
                if c != seq[-1]:
                    seq.append(c)
            tasks.append(("depth", d, seq))
    others = [x for x in WP_NAMES if x not in ("S", "G")]
    for wdt in range(1, 6):
        for _ in range(20):
            tasks.append(("width", wdt, trnd.sample(others, wdt)))
    res = {m: {"depth": {}, "width": {}} for m in ("certified", "all", "model", "oracle")}
    for kind, k, spec in tasks:
        for m in ("certified", "all"):
            dist, nh = sp[m]
            if kind == "depth":
                seq = spec
            else:
                best, seq = float("inf"), None
                for perm in itertools.permutations(spec):
                    cand = ["S"] + list(perm) + ["G"]
                    c = sum(dist[(x, y)] for x, y in zip(cand[:-1], cand[1:]))
                    if c < best:
                        best, seq = c, cand
                if seq is None:
                    seq = ["S"] + list(spec) + ["G"]
            ok, _ = run_ops_plan(seq, libs[m], dist, nh, NEXT[2], model, rnd, p["p_slip"])
            res[m][kind].setdefault(str(k), []).append(int(ok))
        if kind == "depth":
            seq = spec
        else:  # model planner picks order by true-model BFS lengths on its own model
            best, seq = float("inf"), ["S"] + list(spec) + ["G"]
            for perm in itertools.permutations(spec):
                cand = ["S"] + list(perm) + ["G"]
                c = sum(TRUE_D2[WAYPOINTS[x]].get(WAYPOINTS[y], 999)
                        for x, y in zip(cand[:-1], cand[1:]))
                if c < best:
                    best, seq = c, cand
        ok = run_model_plan(seq, NEXT[2], model, rnd, p["p_slip"], TRUE_D2)
        res["model"][kind].setdefault(str(k), []).append(int(ok))
        # reference: same replanning executor with the TRUE post-shift map
        ok = run_model_plan(seq, NEXT[2], NEXT[2], rnd, p["p_slip"], TRUE_D2)
        res["oracle"][kind].setdefault(str(k), []).append(int(ok))
    summ = {m: {kind: {k: float(np.mean(v)) for k, v in res[m][kind].items()}
                for kind in ("depth", "width")} for m in res}
    return dict(success=summ, n_tag=n_tag, n_certified=len(certified),
                n_native=len(native), n_stale=stale,
                n_pairs_certified=len(libs["certified"]), n_pairs_all=len(libs["all"]),
                cert_steps=spent1 + spent2)


# --------------------------------------------------------- statistics ------
T_CRIT = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31,
          9: 2.26, 10: 2.23, 11: 2.20, 12: 2.18, 13: 2.16, 14: 2.14, 15: 2.13,
          16: 2.12, 17: 2.11, 18: 2.10, 19: 2.09, 20: 2.09, 25: 2.06, 30: 2.04}


def mci(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return float(x.mean()), 0.0
    t = T_CRIT.get(n - 1, 1.96 if n > 31 else 2.04)
    return float(x.mean()), float(t * x.std(ddof=1) / math.sqrt(n))


def recovery(perf, costs, steps, T, target):
    h = T // 2
    post = perf[h:]
    for e in range(4, len(post)):
        if np.mean(post[e - 4:e + 1]) >= target:
            return e + 1, int(sum(costs[h:h + e + 1])), int(sum(steps[h:h + e + 1])), True
    return len(post), int(sum(costs[h:])), int(sum(steps[h:])), False


def run_metrics(r, T, H):
    perf = np.array(r["perf"])
    h = T // 2
    pre_perf = float(perf[h - 20:h].mean())
    opt_post = 1 - 24 / H
    rec_self = recovery(perf, r["ep_cost"], r["ep_steps"], T, 0.9 * pre_perf)
    rec_opt = recovery(perf, r["ep_cost"], r["ep_steps"], T, 0.9 * opt_post)
    ts = r["tot_steps"]
    return dict(
        pre_cum_perf=float(perf[:h].sum()),
        pre_perf_last20=pre_perf,
        post_cum_perf=float(perf[h:].sum()),
        pre_units=int(sum(r["ep_cost"][:h])),
        pre_stray_units=int(sum(r["ep_stray_cost"][:h])),
        pre_stray_frac=float(sum(r["ep_stray_cost"][:h]) / max(1, sum(r["ep_cost"][:h]))),
        planetes_mode_units_pre=int(sum(r["ep_mode_stray_cost"][:h])),
        total_units=int(sum(r["ep_cost"])),
        rec_eps_self=rec_self[0], rec_units_self=rec_self[1], rec_steps_self=rec_self[2],
        recovered_self=int(rec_self[3]),
        rec_eps_opt=rec_opt[0], rec_units_opt=rec_opt[1], rec_steps_opt=rec_opt[2],
        recovered_opt=int(rec_opt[3]),
        tv_share_pre=ts[0] and r["tv_steps"][0] / ts[0],
        tv_share_post=ts[1] and r["tv_steps"][1] / ts[1],
        n_tag=r["probe"]["n_tag"], n_certified=r["probe"]["n_certified"],
        n_native=r["probe"]["n_native"], n_stale=r["probe"]["n_stale"],
        max_legs=r["max_legs"], cert_steps=r["probe"]["cert_steps"],
    )


# --------------------------------------------------------------- main ------
AGENTS = ["greedy", "egreedy", "curiosity", "planetes"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--out", default="/tmp/maze/out")
    ap.add_argument("--seeds", type=int, default=None)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--no-sweep", action="store_true")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    if args.quick:
        over_base = dict(T=100)
        seeds = list(range(args.seeds or 4))
    else:
        over_base = {}
        seeds = list(range(args.seeds or 20))
    T = over_base.get("T", DEFAULT["T"])
    H = DEFAULT["H"]
    jobs = []
    for cond in ("clean", "tv"):
        for ag in AGENTS:
            for sd in seeds:
                jobs.append((ag, sd, cond, dict(over_base)))
    sweeps = []
    if not args.no_sweep:
        for bta in (0.01, 0.2):
            sweeps.append(("curiosity", dict(beta=bta)))
        for th in (0.05, 0.3):
            sweeps.append(("planetes", dict(theta=th)))
        for kp in (0.05, 0.3):
            sweeps.append(("planetes", dict(kappa=kp)))
        # POST-HOC (added after seeing that a 20-step patience radius from S
        # cannot reach the top of the right column): patience sweep
        for gp in (0.97, 0.98):
            sweeps.append(("planetes", dict(gamma_int=gp)))
        # POST-HOC ablations to attribute the noisy-TV result:
        sweeps.append(("planetes", dict(d_hi=1.01)))              # overload gate off
        sweeps.append(("planetes", dict(planetes_signal="err")))  # error instead of LP
        sweeps.append(("planetes", dict(planetes_signal="err", d_hi=1.01)))
        for cond in ("clean", "tv"):
            for ag, ov in sweeps:
                for sd in seeds:
                    o = dict(over_base)
                    o.update(ov)
                    jobs.append((ag, sd, cond, o))
    t0 = time.time()
    with Pool(args.procs) as pool:
        results = pool.map(run_agent, jobs, chunksize=1)
    print(f"ran {len(jobs)} runs in {time.time() - t0:.1f}s")

    def key_of(r):
        extra = {k: v for k, v in r["over"].items() if k != "T"}
        tag = r["agent"] + ("" if not extra else "[" + ",".join(f"{k}={v}" for k, v in extra.items()) + "]")
        return r["cond"], tag

    groups = {}
    for r in results:
        groups.setdefault(key_of(r), []).append(r)
    summary = {}
    rows = []
    metric_names = None
    for (cond, tag), rs in sorted(groups.items()):
        ms = [run_metrics(r, T, H) for r in rs]
        metric_names = list(ms[0])
        entry = {m: mci([x[m] for x in ms]) for m in metric_names}
        # probe
        pr = {}
        for mode in ("certified", "all", "model", "oracle"):
            for kind in ("depth", "width"):
                for k in rs[0]["probe"]["success"][mode][kind]:
                    pr[f"{mode}_{kind}{k}"] = mci([r["probe"]["success"][mode][kind][k] for r in rs])
        entry["probe"] = pr
        entry["n_seeds"] = len(rs)
        entry["aborts"] = {k: float(np.mean([r["aborts"][k] for r in rs])) for k in rs[0]["aborts"]}
        summary[f"{cond}/{tag}"] = entry
        rows.append((cond, tag, entry))
    # curves and heatmaps for figures (main agents only)
    curves, heat = {}, {}
    for (cond, tag), rs in groups.items():
        if tag in AGENTS:
            curves[f"{cond}/{tag}"] = np.array([r["perf"] for r in rs]).tolist()
            heat[f"{cond}/{tag}"] = dict(
                pre_stray=np.mean([r["pre_stray_vis"] for r in rs], 0).tolist(),
                post=np.mean([r["post_vis"] for r in rs], 0).tolist(),
                pre=np.mean([r["pre_vis"] for r in rs], 0).tolist())
    out = dict(params=DEFAULT, overrides=over_base, seeds=seeds, T=T, H=H,
               sweeps=[(a, o) for a, o in sweeps], summary=summary,
               runtime_s=time.time() - t0,
               open_phase1=OPEN[1], open_phase2=OPEN[2],
               S=S0, G=GOAL, TV=TV, BLOCK=BLOCK, waypoints=WAYPOINTS)
    with open(os.path.join(args.out, "results.json"), "w") as f:
        json.dump(out, f, indent=1)
    with open(os.path.join(args.out, "curves_heatmaps.json"), "w") as f:
        json.dump(dict(curves=curves, heat=heat), f)
    # per-seed raw metrics CSV
    with open(os.path.join(args.out, "per_seed_metrics.csv"), "w") as f:
        f.write("cond,agent_config,seed," + ",".join(metric_names) + "\n")
        for (cond, tag), rs in sorted(groups.items()):
            for r in rs:
                m = run_metrics(r, T, H)
                f.write(f"{cond},\"{tag}\",{r['seed']}," + ",".join(str(m[k]) for k in metric_names) + "\n")
    # paired (same-seed) differences: planetes minus each baseline
    paired = {}
    with open(os.path.join(args.out, "paired_vs_planetes.csv"), "w") as f:
        f.write("cond,metric,baseline,mean_diff_planetes_minus_baseline,ci95,n_planetes_higher,n_tie,n_planetes_lower\n")
        for cond in ("clean", "tv"):
            pm = {r["seed"]: run_metrics(r, T, H) for r in groups[(cond, "planetes")]}
            for bl in ("greedy", "egreedy", "curiosity"):
                bm = {r["seed"]: run_metrics(r, T, H) for r in groups[(cond, bl)]}
                for met in ("pre_cum_perf", "pre_perf_last20", "pre_stray_units", "rec_eps_opt",
                            "rec_units_opt", "post_cum_perf", "tv_share_pre"):
                    d = np.array([pm[k][met] - bm[k][met] for k in sorted(pm)])
                    mu, ci = mci(d)
                    cnt = (int((d > 0).sum()), int((d == 0).sum()), int((d < 0).sum()))
                    paired[f"{cond}/{met}/planetes-{bl}"] = dict(mean=mu, ci95=ci, higher_tie_lower=cnt)
                    f.write(f"{cond},{met},{bl},{mu:.4g},{ci:.3g},{cnt[0]},{cnt[1]},{cnt[2]}\n")
    out["paired"] = paired
    with open(os.path.join(args.out, "results.json"), "w") as f:
        json.dump(out, f, indent=1)
    # summary table CSV
    cols = ["pre_cum_perf", "pre_perf_last20", "pre_units", "pre_stray_units", "pre_stray_frac",
            "rec_eps_self", "rec_units_self", "recovered_self", "rec_eps_opt", "rec_units_opt",
            "recovered_opt", "post_cum_perf", "total_units", "tv_share_pre", "tv_share_post",
            "n_tag", "n_certified", "n_native", "n_stale", "max_legs"]
    pcols = [f"{m}_depth{d}" for m in ("certified", "all", "model", "oracle") for d in (1, 3, 5, 8)] + \
            [f"{m}_width{w}" for m in ("certified", "all", "model", "oracle") for w in (1, 3, 5)]
    with open(os.path.join(args.out, "summary_table.csv"), "w") as f:
        f.write("cond,agent_config,n_seeds," + ",".join(f"{c}_mean,{c}_ci95" for c in cols + pcols) + "\n")
        for cond, tag, e in rows:
            vals = [e[c] for c in cols] + [e["probe"].get(c, (float("nan"), 0)) for c in pcols]
            f.write(f"{cond},\"{tag}\",{e['n_seeds']}," + ",".join(f"{m:.4g},{c:.3g}" for m, c in vals) + "\n")
    make_figures(args.out, out, curves, heat, summary, T)
    print_table(rows)


def print_table(rows):
    cols = ["pre_cum_perf", "pre_stray_units", "rec_eps_self", "rec_eps_opt", "rec_units_opt",
            "recovered_opt", "tv_share_pre", "n_certified", "n_stale"]
    for cond, tag, e in rows:
        print(f"{cond:5s} {tag:32s} " + "  ".join(f"{c}={e[c][0]:.3g}±{e[c][1]:.2g}" for c in cols))
        pr = e["probe"]
        print("      probe d1/d3/d5/d8 oracle:" + "/".join(f"{pr['oracle_depth'+str(d)][0]:.2f}" for d in (1, 3, 5, 8)) + " cert:" + "/".join(f"{pr['certified_depth'+str(d)][0]:.2f}" for d in (1, 3, 5, 8))
              + " all:" + "/".join(f"{pr['all_depth'+str(d)][0]:.2f}" for d in (1, 3, 5, 8))
              + " model:" + "/".join(f"{pr['model_depth'+str(d)][0]:.2f}" for d in (1, 3, 5, 8))
              + " | w1/w3/w5 cert:" + "/".join(f"{pr['certified_width'+str(d)][0]:.2f}" for d in (1, 3, 5))
              + " all:" + "/".join(f"{pr['all_width'+str(d)][0]:.2f}" for d in (1, 3, 5))
              + " model:" + "/".join(f"{pr['model_width'+str(d)][0]:.2f}" for d in (1, 3, 5))
              + f" aborts={e['aborts']}")


# ------------------------------------------------------------ figures ------
COLORS = {"greedy": "#1f77b4", "egreedy": "#7f7f7f", "curiosity": "#d62728", "planetes": "#2ca02c"}


def make_figures(outdir, out, curves, heat, summary, T):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    h = T // 2
    # (1) reward curves around the shift
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, cond in zip(axes, ("clean", "tv")):
        for ag in AGENTS:
            c = np.array(curves[f"{cond}/{ag}"])
            k = 5
            sm = np.array([np.convolve(row, np.ones(k) / k, mode="valid") for row in c])
            x = np.arange(k - 1, c.shape[1])
            m = sm.mean(0)
            ci = 2.09 * sm.std(0, ddof=1) / np.sqrt(sm.shape[0])
            ax.plot(x, m, color=COLORS[ag], label=ag, lw=1.6)
            ax.fill_between(x, m - ci, m + ci, color=COLORS[ag], alpha=0.18, lw=0)
        ax.axvline(h, color="k", ls="--", lw=1)
        ax.text(h + 2, 0.02, "maze shift", fontsize=9)
        ax.set_title(f"Episode performance ({cond} maze{' + noisy TV' if cond == 'tv' else ''})")
        ax.set_xlabel("episode")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("performance = 1 - steps/H (0 if goal missed)\n5-ep moving mean, ±95% CI")
    axes[0].legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "fig1_reward_curves.png"), dpi=120)
    plt.close(fig)

    # (2) two frames heatmaps (clean condition)
    open2 = np.array(out["open_phase1"]).reshape(N, N)
    fig, axes = plt.subplots(2, 4, figsize=(14, 7))
    for j, ag in enumerate(AGENTS):
        for i, (field, title) in enumerate((("pre_stray", "pre-shift STRAY visits\n(non-greedy steps)"),
                                             ("post", "post-shift visits\n(first 30 episodes)"))):
            ax = axes[i, j]
            v = np.array(heat[f"clean/{ag}"][field]).reshape(N, N)
            img = np.log1p(v)
            img = np.ma.masked_where(~open2, img)
            cmap = plt.get_cmap("magma").copy()
            cmap.set_bad("#cccccc")
            im = ax.imshow(img, cmap=cmap)
            for nm, (rr, cc) in (("S", divmod(S0, N)), ("G", divmod(GOAL, N))):
                ax.text(cc, rr, nm, ha="center", va="center", color="cyan", fontsize=10, weight="bold")
            br, bc = divmod(BLOCK, N)
            ax.text(bc, br, "x", ha="center", va="center", color="lime", fontsize=11, weight="bold")
            tr, tc = divmod(TV, N)
            ax.text(tc, tr, "tv", ha="center", va="center", color="white", fontsize=7)
            ax.set_xticks([])
            ax.set_yticks([])
            tot = v.sum()
            ax.set_title(f"{ag}: {title}\ntotal={tot:.0f} visits/seed", fontsize=9)
            fig.colorbar(im, ax=ax, fraction=0.046, pad=0.02, label="log(1+visits)")
    fig.suptitle("Two frames (clean maze, mean over seeds): straying before the shift vs. foothold after it.  "
                 "x = cell blocked at shift; grey = wall; colour scale differs per panel",
                 fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "fig2_two_frames_heatmaps.png"), dpi=120)
    plt.close(fig)

    # (3) composition probe by depth and width (clean condition)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.4), sharey=True)
    styles = {"certified": "-", "all": "--", "model": ":"}
    for ax, kind, ks in ((axes[0], "depth", range(1, 9)), (axes[1], "width", range(1, 6))):
        for ag in AGENTS:
            pr = summary[f"clean/{ag}"]["probe"]
            for mode in ("certified", "all", "model"):
                m = [pr[f"{mode}_{kind}{k}"][0] for k in ks]
                ax.plot(list(ks), m, styles[mode], color=COLORS[ag], marker="o", ms=3,
                        label=f"{ag} / {mode}")
        pr = summary["clean/greedy"]["probe"]
        ax.plot(list(ks), [pr[f"oracle_{kind}{k}"][0] for k in ks], "-", color="k", lw=2.5, alpha=0.5,
                label="oracle (true map, replanning)")
        ax.set_xlabel(f"task {kind} ({'legs to chain' if kind == 'depth' else 'waypoints, any order, then G'})")
        ax.set_title(f"Compositional probe by {kind} (post-shift maze)")
        ax.grid(alpha=0.3)
        if kind == "depth":
            ax.axvspan(3.5, 8.5, color="k", alpha=0.05)
            ax.text(3.6, 0.95, "deeper than one S->G run (3 legs)", fontsize=8)
    axes[0].set_ylabel("success rate (mean over seeds)")
    h_, l_ = axes[0].get_legend_handles_labels()
    fig.legend(h_, l_, fontsize=8, ncol=5, loc="lower center", frameon=False)
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    fig.savefig(os.path.join(outdir, "fig3_composition_probe.png"), dpi=120)
    plt.close(fig)

    # (4) noisy TV time share, incl. sweeps
    keys = [k for k in summary if k.startswith("tv/")]
    keys.sort(key=lambda k: (AGENTS.index(k.split("/")[1].split("[")[0]), k))
    fig, ax = plt.subplots(figsize=(11, 4.3))
    x = np.arange(len(keys))
    pre = [summary[k]["tv_share_pre"] for k in keys]
    post = [summary[k]["tv_share_post"] for k in keys]
    ax.bar(x - 0.2, [m for m, _ in pre], 0.4, yerr=[c for _, c in pre], label="pre-shift", color="#9467bd", capsize=2)
    ax.bar(x + 0.2, [m for m, _ in post], 0.4, yerr=[c for _, c in post], label="post-shift", color="#ff7f0e", capsize=2)
    ax.set_xticks(x)
    ax.set_xticklabels([k[3:] for k in keys], rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("share of env steps on the noisy-TV cell")
    ax.set_title("Noisy-TV control: time spent on the flickering cell (mean ±95% CI)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "fig4_noisy_tv_share.png"), dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    main()
