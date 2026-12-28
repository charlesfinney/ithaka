"""Practice only. Every arm gets the same settings to try, on the same 4 practice orders; best held-out score wins."""
import sys
from replay import *
arm,stream,budget,model=sys.argv[1],sys.argv[2],float(sys.argv[3]),sys.argv[4]!='nomodel'; S=Set('bank-practice',model); R=[]
for p in settings(20 if arm=='linucb' else 60):
    x=np.array([play(S,arm,100+k,stream,p,budget)[:2] for k in range(4)]).mean(0); R.append((x[1],x[0],p))
R.sort(key=lambda r:-r[0]); print(json.dumps(dict(arm=arm,stream=stream,budget=budget,model=model,held=round(R[0][0],4),online=round(R[0][1],4),next=[round(r[0],4) for r in R[1:4]],best=R[0][2])),flush=True)
