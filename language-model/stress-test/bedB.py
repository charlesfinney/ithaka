"""Test bed 2: the language model's own weights change. Qwen2.5-0.5B reads a stream of 128-token text chunks and learns
next-token prediction from each one, changing its top two layers (of 24). Lower layers stay as they are; their output is
saved once per chunk. The stream holds learnable new text (bank customer messages, then patient self-descriptions: a real
shift) and garbage bursts (Wikipedia with a share of its tokens replaced at random, 30-100%). Known knowledge = Wikipedia.

Arms differ only in g_t:  theta += -rate * g_t * grad(loss of this chunk).   (plain SGD, as in bed 1)
python bedB.py cache POOL     -> builds and caches chunks for a pool (practice | test | fresh)
"""
import sys, json, math, numpy as np, torch, torch.nn.functional as F
import pyarrow.parquet as pq
M = 'm/Qwen2.5-0.5B'; L = 128; K = 2; NL = 24
torch.set_num_threads(int(__import__('os').environ.get('T', '4')))

def texts(pool):
    """three disjoint pools from public data"""
    g = np.random.default_rng({'practice': 1, 'test': 2, 'fresh': 3}[pool])
    bank = [json.loads(l)['text'] for l in open('d/bank-train.jsonl' if pool != 'test' else 'd/bank-test.jsonl')]
    ddx = [r['PATIENT_PROFILE'].replace('patient profile: ""', '').strip('"') for r in pq.read_table('d/ddx-validate.parquet' if pool != 'test' else 'd/ddx-test.parquet').to_pylist()]
    wf = {'practice': 'validation', 'test': 'test', 'fresh': 'validation'}[pool]
    wiki = [r['text'] for r in pq.read_table(f'd/wiki/wikitext-103-raw-v1/{wf}-00000-of-00001.parquet').to_pylist() if len(r['text']) > 200 and not r['text'].startswith(' =')]
    def split(a):   # practice and fresh share files; each takes its own half
        a = list(a); i = np.random.default_rng(0).permutation(len(a)); h = len(a) // 2
        return [a[j] for j in (i[:h] if pool == 'practice' else i[h:] if pool == 'fresh' else i)]
    return {k: [v[j] for j in g.permutation(len(v))] for k, v in dict(bank=split(bank), ddx=split(ddx), wiki=split(wiki)).items()}

def chunks(tok, docs, n, sep='\n'):
    ids = []; out = []
    for d in docs:
        ids += tok(d + sep)['input_ids']
        while len(ids) >= L and len(out) < n: out.append(ids[:L]); ids = ids[L:]
        if len(out) >= n: break
    return out

def build(pool):
    from transformers import AutoTokenizer, AutoModelForCausalLM
    tok = AutoTokenizer.from_pretrained(M); mod = AutoModelForCausalLM.from_pretrained(M, dtype=torch.float32).eval()
    T = texts(pool); g = np.random.default_rng(10)
    C = dict(bank=chunks(tok, T['bank'], 420), ddx=chunks(tok, T['ddx'], 420), wiki=chunks(tok, T['wiki'], 420))
    garb = []; lev = []
    for c in chunks(tok, T['wiki'][::-1], 240):   # garbage: other Wikipedia chunks, a share q of tokens replaced by random tokens
        q = float(g.uniform(.3, 1.)); c = np.array(c); m = g.random(L) < q; c[m] = g.integers(0, 151000, m.sum()); garb.append(c.tolist()); lev.append(q)
    C['garbage'] = garb
    out = {};
    with torch.no_grad():
        for k, v in C.items():
            X = torch.tensor(v); H = []
            for b in range(0, len(X), 8):
                hs = mod.model(input_ids=X[b:b + 8], output_hidden_states=True).hidden_states[NL - K]; H.append(hs.half())
            out[k] = (X, torch.cat(H)); print(pool, k, len(X), flush=True)
    torch.save(dict(out=out, lev=lev), f'd/bedB-{pool}.pt')

class Top:
    """the top K layers, final norm and output head of Qwen2.5-0.5B"""
    def __init__(s):
        from transformers import AutoModelForCausalLM
        m = AutoModelForCausalLM.from_pretrained(M, dtype=torch.float32).eval()
        s.layers = m.model.layers[NL - K:]; s.norm = m.model.norm; s.rot = m.model.rotary_emb; s.head = m.lm_head
        for p in m.parameters(): p.requires_grad_(False)
        s.params = [p for l in s.layers for p in l.parameters()]
        s.init = [p.detach().clone() for p in s.params]
        s.pos = torch.arange(L)[None]
    def reset(s):
        with torch.no_grad():
            for p, q in zip(s.params, s.init): p.copy_(q)
    def loss(s, h, ids, grad=False):
        """mean next-token loss of chunk(s); h: B x L x D cached input to layer NL-K"""
        h = h.float(); pe = s.rot(h, s.pos.expand(h.shape[0], -1))
        with torch.set_grad_enabled(grad):
            for l in s.layers: h = l(h, attention_mask=None, position_ids=s.pos, position_embeddings=pe)
            if isinstance(h, tuple): h = h[0]
            lg = s.head(s.norm(h))[:, :-1]
            return F.cross_entropy(lg.reshape(-1, lg.shape[-1]), ids[:, 1:].reshape(-1), reduction='none').view(len(ids), -1).mean(1)

def world(D, seed, n=500):
    """one stream of n chunks: bank text first, then from t_shift mostly patient text; one or two garbage bursts"""
    g = np.random.default_rng(seed); t_shift = int(g.integers(150, 300)); bursts = []
    for _ in range(int(g.integers(1, 3))):
        Lb = int(g.integers(30, 81)); s0 = int(g.integers(60, n - Lb)); bursts.append((s0, s0 + Lb))
    nb = len(D['bank'][0]); nd = len(D['ddx'][0]); ng = len(D['garbage'][0])
    tr_b = g.permutation(nb)[:nb - 60]; tr_d = g.permutation(nd)[:nd - 60]   # the rest is held out for the end-of-stream check
    seq = []
    for t in range(n):
        if any(a <= t < b for a, b in bursts): seq.append(('garbage', int(g.integers(ng))))
        elif t < t_shift or g.random() < .3: seq.append(('bank', int(g.choice(tr_b))))
        else: seq.append(('ddx', int(g.choice(tr_d))))
    held = dict(bank=sorted(set(range(nb)) - set(tr_b))[:40], ddx=sorted(set(range(nd)) - set(tr_d))[:40], wiki=list(range(40)))
    return dict(seq=seq, t_shift=t_shift, bursts=bursts, held=held)

def heldout(top, D, w):
    with torch.no_grad():
        return {k: float(np.mean([float(top.loss(D[k][1][i:i + 1], D[k][0][i:i + 1])) for i in v])) for k, v in w['held'].items()}

def run(top, D, w, arm, p, seed=0):
    top.reset(); g = np.random.default_rng(seed); rate = p['rate']
    pre = []; gates = []; em_err = 0.; mloss = None; vloss = 1.; probes = []; prog = 0.; buf = []
    for t, (k, i) in enumerate(w['seq']):
        h, ids = D[k][1][i:i + 1], D[k][0][i:i + 1]
        lo = top.loss(h, ids, grad=True)[0]; lv = float(lo); pre.append((k, lv))
        if mloss is None: mloss = lv
        z = (lv - mloss) / math.sqrt(vloss + 1e-6); gt = 1.
        if arm == 'trunc': gt = float(z < p['z'])
        elif arm == 'stress_err': gt = 1 - 1 / (1 + math.exp(-p['k'] * (em_err - p['th'])))
        elif arm == 'cortisol': gt = 1 - 1 / (1 + math.exp(-p['k'] * (em_err - p['a'] * prog - p['th'])))
        hold = arm == 'cortisol' and t % p['m'] == 0
        if hold: probes = (probes + [(k, i, lv)])[-p['np']:]
        if gt > 0 and not hold:
            top_grad = torch.autograd.grad(lo, top.params)
            with torch.no_grad():
                for q, d in zip(top.params, top_grad): q.add_(d, alpha=-rate * gt)
        if arm == 'replay' and t % p['every'] == 0:   # rehearse old Wikipedia (what the model knew) and earlier stream chunks
            for kk, ii in ([('wiki', int(g.integers(40, len(D['wiki'][0]))))] + ([buf[g.integers(len(buf))]] if buf else [])):
                lr_ = top.loss(D[kk][1][ii:ii + 1], D[kk][0][ii:ii + 1], grad=True)[0]
                gr = torch.autograd.grad(lr_, top.params)
                with torch.no_grad():
                    for q, d in zip(top.params, gr): q.add_(d, alpha=-rate)
        if arm == 'replay': buf.append((k, i))
        gates.append(gt)
        e = max(0., z); em_err += p.get('b', .1) * (e - em_err)
        mloss += .05 * (lv - mloss); vloss += .05 * ((lv - mloss) ** 2 - vloss)
        if arm == 'cortisol' and probes and t % 5 == 4:
            with torch.no_grad():
                now = np.mean([float(top.loss(D[a][1][b:b + 1], D[a][0][b:b + 1])) for a, b, _ in probes])
            prog = (np.mean([c for _, _, c in probes]) - now) / math.sqrt(vloss + 1e-6)
    return dict(pre=pre, gates=gates, held=heldout(top, D, w))

if __name__ == '__main__' and sys.argv[1] == 'cache': build(sys.argv[2])
