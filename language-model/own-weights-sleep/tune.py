"""Practice cases only. Every learner gets the same number of random settings (60), each tried on the same 4 orders. The best mean after the first 100 cases wins.
python tune.py ARM patients|bank  -> prints the best settings as JSON"""
from striatum import *
def bench(which,arm,part):
    from bank import Bank
    nm=arm.endswith('no_model')
    if which=='bank': return Bank(part,model=not nm)
    b=Bench('test' if part=='test' else 'validate'); return codes(b) if nm else b
def codes(b):
    """same rivals, no language model: the patient's symptom codes in place of the model's state, and no preference from the model"""
    w,V=np.linalg.eigh(b.S); k=min(256,(w>1e-9).sum()); H=V[:,-k:]*np.sqrt(np.maximum(0,w[-k:])); b.H=np.c_[H/np.linalg.norm(H,axis=1,keepdims=True),np.ones(len(H))]; b.lp=[np.zeros(len(c)) for c in b.c]; return b
ARMS=dict(dopamine=dict(signal='dopamine'),reward=dict(signal='reward'),average=dict(signal='average'),sign=dict(signal='sign'),shuffled=dict(signal='shuffled'),told=dict(signal='told'),sleep=dict(signal='dopamine',replay=20),reward_sleep=dict(signal='reward',replay=20),average_sleep=dict(signal='average',replay=20),dopamine_no_model=dict(signal='dopamine'),sleep_no_model=dict(signal='dopamine',replay=20),frozen={},bandit={},counts={})
def play(b,arm,order,p,seed=0):
    if arm=='frozen': return [(int(i),int(b.c[i][b.lp[i].argmax()]),int(b.c[i][b.lp[i].argmax()]==b.y[i])) for i in order]
    if arm=='bandit': return bandit(b,order,p['prior'],p['bonus'],p['ridge'])
    if arm=='counts': return counts(b,order,p['prior'],p['bonus'])
    return striatum(b,order,rate=p['rate'],prior=p['prior'],bonus=p['bonus'],decay=p['decay'],penalty=p['penalty'],seed=seed,**ARMS[arm])
if __name__=='__main__':
    arm=sys.argv[1]; which=sys.argv[2]; b=bench(which,arm,'practice'); n=len(b.y); g=np.random.default_rng(1); O=[np.random.default_rng(100+o).permutation(n) for o in range(4)]; R=[]
    part,parts=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else (0,1)   # split a slow search over several processes
    for t in range(60):
        p=dict(rate=float(10**g.uniform(-1.5,.3)),prior=float(10**g.uniform(-3,-.5)),bonus=float(g.choice([0,.1,.2,.3,.5,.8,1.2,2.])),decay=float(g.choice([0,0,.003,.01,.03,.1])),penalty=float(g.choice([0,.1,.5,1])),ridge=float(10**g.uniform(-2,.5)))
        if t%parts!=part: continue
        R.append((float(np.mean([np.array([x[2] for x in play(b,arm,o,p)])[100:].mean() for o in O])),p))
    R.sort(key=lambda r:-r[0]); keep=[k for k in R[0][1] if k in (('prior','bonus','ridge') if arm=='bandit' else ('prior','bonus') if arm=='counts' else ('rate','prior','bonus','decay')+(('penalty',) if 'reward' in arm else ()))]
    print(json.dumps(dict(arm=arm,data=which,right=round(R[0][0],4),next=[round(r[0],4) for r in R[1:4]],best={k:R[0][1][k] for k in keep})),flush=True)
