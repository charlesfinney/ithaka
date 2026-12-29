"""The rival gets 200 settings, with wide ranges and two ways of exploring, on practice orders as long as the test. 4 orders each."""
from bandit import *
b=Bench('validate'); g=np.random.default_rng(3); O=[np.random.default_rng(100+o).permutation(len(b.y))[:920] for o in range(4)]; R=[]
for t in range(200):
    p=dict(prior=float(10**g.uniform(-3,-.3)),bonus=float(10**g.uniform(-1.5,1)),ridge=float(10**g.uniform(-3,.5)),count=t%2); R.append((float(np.mean([bandit2(b,o,**p)[100:].mean() for o in O])),p))
R.sort(key=lambda r:-r[0]); print(json.dumps([dict(right=round(r,4),**p) for r,p in R[:8]]))
