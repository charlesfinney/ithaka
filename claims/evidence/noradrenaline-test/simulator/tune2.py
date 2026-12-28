"""The signal exactly as defined in words: all three inputs count, a threshold, it rises faster than it falls, the brake works."""
import json
from tune import *
def f():
    while True:
        c=full()
        if min(c['a'],c['b'],c['c'])>0 and c['th']>0 and c['down']<c['up']<1 and c['beta']>0: return c
L=[f() for _ in range(2000)]
with Pool(4) as P:
    A=sorted(P.map(ev,[(c,600,1,False) for c in L],chunksize=4),key=lambda z:-np.mean(z[1]))[:15]; B=sorted(P.map(ev,[(c,3000,2,True) for c,_,_ in A]),key=lambda z:-np.mean(z[1]))
for c,x,y in B[:3]: print(np.mean(x),np.round(x,1),np.round(y,1),c)
json.dump(B[0][0],open('asdefined.json','w'))
O=np.load('old/T-practice1-4B.npy'); w=World(3000,240,2); t=json.load(open('tuned.json')); t['as defined']=B[0][0]
for k in ('fixed','full','as defined','surprise','decline','guard'): print('settings from the small model, on the 4B answers:',k,round(100*run(O,w,dict(t[k]))[0].mean(),1))
print('4B best fixed',round(100*run(O,w,dict(kind='fixed',T0=.1))[0].mean(),1))
