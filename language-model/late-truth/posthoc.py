# Added after the run, no verdict. Replays the memories; no model needed.
import json,numpy as np; from stream import *
H=[json.loads(l) for l in open('scored.jsonl')]; R=load('test','/tmp/d'); S=Sim(R).S; opts=sorted({r['PATHOLOGY'] for r in R}); D=[{opts.index(d[0]) for d in r['DIFFERENTIAL_DIAGNOSIS']} for r in R]
rng=np.random.default_rng(77); order=[int(q) for q in rng.permutation(len(R))]; told=rng.random(len(order))<.3; assert [h['q'] for h in H]==order
y={h['q']:h['y'] for h in H}
for a in ('wait','self:0','loop:0','instant','random'):
    m={}; near=[]; sizes=[]; right=[]; copy=[]
    for n,h in enumerate(H):
        q=h['q']
        if n>=100 and told[n-100]:
            p=H[n-100]; ok=p['a'][a][0]==p['y']
            if a=='wait' and ok: m[p['q']]=p['y']
            if a=='loop:0' and not ok: m.pop(p['q'],None)
        if n>=100:
            top=sorted(m,key=lambda i:(-S[q,i],i))[:2]
            if top: near.append(m[top[0]]==y[q]); right.append(np.mean([m[i]==y[i] for i in top])); copy.append(h['a'][a][0] in [m[i] for i in top])
            else: near.append(False)
        g=h['a'][a][0]
        if a in('self:0','loop:0'): m[q]=g
        if a=='instant' and g==h['y']: m[q]=g
        if a=='random': m[q]=sorted(D[q])[int(np.random.default_rng([77,q]).integers(len(D[q])))]
    print(f"{a:8s} memories at end {len(m):4d}, right {100*np.mean([m[i]==y[i] for i in m]):.0f}% | shown memories right {100*np.mean(right):.0f}% | answer repeats a shown one {100*np.mean(copy):.0f}% | copying the nearest memory, no model: {100*np.mean(near):.1f}%")
c=lambda a:np.array([h['a'][a][0]==h['y'] for h in H],float)
d=(c('loop:0')-c('self:0'))[100:]; print('loop minus self by quarter',[f"{100*x.mean():.1f}+-{196*x.std()/len(x)**.5:.1f}" for x in np.array_split(d,4)])
w=(c('self:0')-c('wait'))[100:]; print('self minus wait by quarter',[f"{100*x.mean():.1f}+-{196*x.std()/len(x)**.5:.1f}" for x in np.array_split(w,4)])
w=(c('loop:0')-c('wait'))[100:]; print('loop minus wait by quarter',[f"{100*x.mean():.1f}+-{196*x.std()/len(x)**.5:.1f}" for x in np.array_split(w,4)])
