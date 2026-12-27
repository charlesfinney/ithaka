import sys,random; sys.path.insert(0,'/tmp/w/v2')
from collections import deque
import operator_world as ow
from operator_world import *
import gate_world as gw
# 1 distances: closed-door BFS equals open-door distance for every reachable cell
bad=0; r=random.Random(5); ra,rb,_=make_rules(3)
for _ in range(200):
    t=Task(r,rb,r.randint(1,8),r.randint(1,3),[1]*C,[1]*C); op=0
    for e in range(t.nd):
        if (t.par[e]==0 or op>>(t.par[e]-1)&1) and r.random()<.7: op|=1<<e
    d={t.start:0}; q=deque([t.start])
    while q:
        c=q.popleft()
        for n,e in t.adj[c]:
            if (e<0 or op>>e&1) and n not in d: d[n]=d[c]+1; q.append(n)
    bad+=any(t.dist(t.start)[k]!=v for k,v in d.items()); bad+={k//9 for k in d}!=set(t.rooms(op))
print("distance mismatches",bad)
# 2 every task is solvable if keys never fail
sure=[[float(x>.9) for x in row] for row in rb]; fail=0
for _ in range(100):
    t=Task(r,rb,r.randint(1,6),1,[1]*C,[1]*C); fail+=not solve(t,sure,"estimate",sure,10**6,r)[0]
print("unsolvable",fail)
# 3 certificate rule equals the Beta posterior (numeric integral)
def post(s,f):
    xs=[(i+.5)/20000 for i in range(20000)]; w=[x**s*(1-x)**f for x in xs]; return sum(b for a,b in zip(xs,w) if a>.9)/sum(w)
print([(s,f,upper_ok(s,f),round(post(s,f),3)) for s,f in((27,0),(28,0),(40,1),(45,1),(60,2),(64,2))])
# 4 gate: conformal bound covers
import statistics
rr=random.Random(1); cov=[]
for _ in range(4000):
    v=[30. if rr.random()<.2 else 1. for _ in range(60)]; cov.append((30. if rr.random()<.2 else 1.)<=gw.upper(v,.02))
print("coverage",sum(cov)/4000)
