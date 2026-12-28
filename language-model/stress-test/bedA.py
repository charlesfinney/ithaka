"""Test bed 1 (fast). The language model (Qwen2.5-1.5B-Instruct) stays frozen and reads each bank message.
A plastic layer of weights (one row per kind of request) learns from the label it is told, one message at a time.
The stream holds garbage bursts (random labels: unlearnable) and real changes (new kinds of request appear; some old
labels are renamed for good: learnable). The learner never sees which is which. Scoring uses the true current labels.

Arms differ only in g_t, the factor on the learning rate:  W += rate * g_t * grad(log p(told label)).
"""
import json, sys, numpy as np
A = 77

def load(split, parts=1, dim=256, basis_rows=None, basis=None):
    """features of all extracted messages; the projection is fitted on basis_rows only (the practice pool)"""
    R = [json.loads(l) for l in open(f'd/bank-{split}.jsonl')]
    H = np.zeros((len(R), 896), np.float32)
    for p in range(parts):
        z = np.load(f'd/feat-{split}-{p}.npz'); H[z['idx']] = z['H']
    y = np.array([r['label'] for r in R])
    if basis is None:
        B = H[basis_rows]; mu = B.mean(0); sd = B.std(0) + 1e-6; V = np.linalg.svd((B - mu) / sd, full_matrices=False)[2][:dim]; basis = (mu, sd, V)
    mu, sd, V = basis; Z = ((H - mu) / sd) @ V.T; Z /= np.maximum(1e-9, np.linalg.norm(Z, axis=1, keepdims=True))
    return np.c_[Z, np.ones(len(Z))].astype(np.float64), y, basis

def stream(y, pool, seed, n=2400):
    """one world: returns order of message ids, told labels, true labels, and event marks"""
    g = np.random.default_rng(seed); cls = g.permutation(A); old, new = cls[:40], cls[40:]
    by = {c: [i for i in pool if y[i] == c] for c in range(A)}
    ren = {c: c for c in range(A)}; k = g.permutation(old)[:10]; ren.update(dict(zip(k, np.roll(k, 1))))   # 10 old kinds swap names for good
    t_new = int(g.integers(700, 1300)); t_ren = int(g.integers(900, 1900))
    bursts = []
    for _ in range(int(g.integers(1, 3))):   # one or two garbage bursts
        L = int(g.integers(100, 351)); s = int(g.integers(400, n - L)); bursts.append((s, s + L, float(g.uniform(.6, 1.))))
    order, told, true, kind = [], [], [], []
    for t in range(n):
        c = g.choice(old) if (t < t_new or g.random() < .4) else g.choice(new)
        i = int(g.choice(by[c])); lab = ren[c] if t >= t_ren else c
        b = next((q for q in bursts if q[0] <= t < q[1]), None); tl = lab
        if b and g.random() < b[2]: tl = int(g.integers(A))
        order.append(i); true.append(lab); told.append(tl); kind.append(2 if b else 0)
    return dict(order=np.array(order), told=np.array(told), true=np.array(true), burst=np.array(kind) == 2,
                t_new=t_new, t_ren=t_ren, bursts=bursts, old=old, new=new, ren=ren)

def sm(s):
    s = s - s.max(); e = np.exp(s); return e / e.sum()

def run(X, w, arm, p, seed=0, trace=False):
    """returns per-step correctness against the TRUE label (prediction made before the update)"""
    g = np.random.default_rng(seed + 7); d = X.shape[1]; W = np.zeros((A, d)); rate = p['rate']
    right = np.zeros(len(w['order'])); gates = np.zeros(len(w['order']))
    # state for the signals
    em_err = 1.; em_err_slow = 1.; mloss = 1.; vloss = 1.
    buf = []; nbuf = 0                          # replay reservoir
    F = np.zeros((A, d)); anchor = np.zeros((A, d))   # online EWC
    probes = []; prog = 0.; acc_hist = []      # held-out probes for progress
    Ws = np.zeros((A, d)); em_sh = 0.; em_main = 0.   # shadow learner
    C = 0.
    for t, (i, tl, tr) in enumerate(zip(w['order'], w['told'], w['true'])):
        x = X[i]; P = sm(W @ x); a = int(P.argmax()); right[t] = a == tr
        err = float(a != tl); loss = -np.log(P[tl] + 1e-12)
        gt = 1.
        if arm == 'fixed': gt = 1.
        elif arm == 'oracle': gt = 0. if w['burst'][t] else 1.   # knows when garbage arrives: the ceiling for any gate
        elif arm == 'trunc':      # skip anything surprising: loss far above its running level
            z = (loss - mloss) / np.sqrt(vloss + 1e-9); gt = float(z < p['z'])
        elif arm == 'smallloss':  # skip confident disagreement
            gt = float(not (P[a] > p['conf'] and a != tl))
        elif arm == 'stress_err': # stress = recent error alone (the "fuel light"), no progress term
            C = 1 / (1 + np.exp(-p['k'] * (em_err - em_err_slow - p['th']))); gt = 1 - C
        elif arm == 'cortisol':
            S = em_err - em_err_slow - p['a'] * prog; C = 1 / (1 + np.exp(-p['k'] * (S - p['th']))); gt = 1 - C
        elif arm == 'shadow':     # a sandbox learns everything; the main layer learns only when the sandbox predicts the told labels better
            Ps = sm(Ws @ x); em_sh += p['b'] * (float(Ps.argmax() == tl) - em_sh); em_main += p['b'] * (float(a == tl) - em_main)
            C = 1 / (1 + np.exp(-p['k'] * (em_main - em_sh + p['th']))); gt = 1 - C
            Ws += p['rate_s'] * np.outer(np.eye(A)[tl] - Ps, x)
            Ws *= 1 - p['decay_s']
        gates[t] = gt
        hold = arm == 'cortisol' and (t % p['m'] == 0)      # every m-th message is held out as a probe (not trained on at arrival)
        if hold:
            probes.append((t, i, tl, float(a == tl)))
            probes = probes[-p['np']:]
        if not hold and gt > 0:
            G = np.outer(np.eye(A)[tl] - P, x)
            if arm == 'ewc': G -= p['lam'] * F * (W - anchor)
            W += rate * gt * G
        if arm == 'replay' and buf:
            for k in g.integers(0, len(buf), p['k']):
                xi, li = buf[k]; Pq = sm(W @ X[xi]); W += rate * np.outer(np.eye(A)[li] - Pq, X[xi])
        if arm == 'replay':
            nbuf += 1
            if len(buf) < p['size']: buf.append((i, tl))
            elif g.random() < p['size'] / nbuf: buf[g.integers(p['size'])] = (i, tl)
        if arm == 'ewc':
            G0 = np.outer(np.eye(A)[a] - P, x); F += p['fd'] * (G0 ** 2 - F); anchor += p['ad'] * (W - anchor)
        # running statistics
        em_err += p.get('b', .05) * (err - em_err); em_err_slow += p.get('bs', .005) * (err - em_err_slow)
        mloss += .02 * (loss - mloss); vloss += .02 * ((loss - mloss) ** 2 - vloss)
        if arm == 'cortisol' and probes and t % 5 == 0:
            now = np.mean([float(np.argmax(W @ X[q[1]]) == q[2]) for q in probes]); then = np.mean([q[3] for q in probes])
            prog = now - then
    return (right, gates) if trace else right

def score(right, w, warm=100):
    r = right; out = dict(all=r[warm:].mean())
    out['after_new'] = r[w['t_new']:w['t_new'] + 300].mean(); out['after_ren'] = r[w['t_ren']:w['t_ren'] + 300].mean()
    ends = [b[1] for b in w['bursts']]; out['after_burst'] = np.mean([r[e:e + 200].mean() for e in ends])
    out['in_burst'] = r[w['burst']].mean(); out['clean'] = r[~w['burst']][warm:].mean()
    return out
