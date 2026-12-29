"""python score.py TABLE.npy SETTINGS.json OUT.json TOKENS.json SEED   3,000 streams of 240 calls."""
import sys,json
from scipy.stats import wilcoxon
from world import *
X=np.load(sys.argv[1]); CF=json.load(open(sys.argv[2])); cfg=CF['rules']; TF=CF['tuned fixed temperature']; SEED=int(sys.argv[5]); w=World(3000,240,SEED); Z=2.576; res={'settings':cfg}
FIX=[.01]+[round(.1*i,1) for i in range(1,31)]+[3.5,4.,5.,6.,8.,12.]
def go(c):
    c=dict(c)
    if c['kind']=='known': c['found']=np.zeros(w.n,int)
    return run(X,w,c)
H=25; TOK=json.load(open(sys.argv[4]))   # tokens per call by log length
def back(R):
    """R_s, per stream: calls after a break until the second of two successes in a row (H if never), mean over its breaks; and failures in the first H calls after a break"""
    o=np.zeros(w.n); g=np.zeros(w.n)
    for i in range(w.n):
        b=[];q_=[]
        for q in range(1,w.breaks[i].max()+1):
            t=np.flatnonzero(w.breaks[i]==q)[:H]
            if len(t)<H: continue
            r=R[i,t]; c=(r[1:]*r[:-1])>0; b.append(c.argmax()+2 if c.any() else H); q_.append(H-r.sum())
        o[i]=np.mean(b); g[i]=np.mean(q_)
    return o,g
def per(R,m=None):   # success per stream
    return R.mean(1) if m is None else (R*m).sum(1)/m.sum(1)
O={f'fixed {T}':go(dict(kind='fixed',T0=T)) for T in FIX}
for k,c in cfg.items(): O[k]=go(c)
for k in ('deciding','simple surprise','lasting decline','stall only'):     # the same temperatures, taken from another stream of the same reliability: right heat, wrong moment
    T=O[k][2]; O[k+' wrong moment']=go(dict(kind='given',T=np.roll(T,3,axis=0)))
al={k:per(o[0]) for k,o in O.items()}; af={k:per(o[0],w.after) for k,o in O.items()}
bk={k:back(o[0]) for k,o in O.items()}; st={k:v[0] for k,v in bk.items()}; tk=np.array([TOK[min(t,W)] for t in range(w.steps)],float).sum(); pa={k:1000*v*w.steps/tk for k,v in al.items()}
for k,o in O.items(): res[k]={'all':round(100*al[k].mean(),2),'success_first_20_calls':round(100*af[k].mean(),2),'by_reliability':[round(100*al[k][w.rel==j].mean(),1) for j in range(3)],'calls_to_recover':{'mean':round(st[k].mean(),2),'median':round(float(np.median(st[k])),2),'iqr':[round(float(v),2) for v in np.percentile(st[k],[25,75])]},'regret_first_25_calls':round(bk[k][1].mean(),2),'passes_per_1000_tokens':{'mean':round(pa[k].mean(),3),'median':round(float(np.median(pa[k])),3),'iqr':[round(float(v),3) for v in np.percentile(pa[k],[25,75])]}}
bA=max(FIX,key=lambda T:al[f'fixed {T}'].mean()); bB=max(FIX,key=lambda T:af[f'fixed {T}'].mean()); bC=min(FIX,key=lambda T:st[f'fixed {T}'].mean()); res['best fixed in hindsight']={'all':bA,'success_first_20_calls':bB,'calls_to_recover':bC}
def d(a,b): x=100*(a-b); return [round(x.mean(),2),[round(x.mean()-Z*x.std()/w.n**.5,2),round(x.mean()+Z*x.std()/w.n**.5,2)]]
def p(a,b): return float(f'{wilcoxon(a,b).pvalue:.2g}')
def auc(p,q): r=np.argsort(np.argsort(np.r_[p,q]+1e-9*np.random.default_rng(0).random(len(p)+len(q))))+1; return float((r[:len(p)].sum()-len(p)*(len(p)+1)/2)/len(p)/len(q))
def moments(A):
    """noticing: the signal when 5 calls have been made since a break (before the 6th), for breaks that hit a tool in use, against calls when the agent has been on the right tool for 5 calls or more"""
    h=(A==w.good); new=np.zeros_like(h); old=np.zeros_like(h)
    for t in range(6,w.steps):
        old[:,t]=h[:,t-5:t+1].all(1)&(w.since[:,t]>=6)
        if t>=11: new[:,t]=(w.breaks[:,t]>0)&(w.since[:,t]==5)&((A[:,t-11:t-5]==w.good[:,[t-6]]).sum(1)>=5)
    return new,old
# the model's own uncertainty, read in the same run as the signal
def ent(A,R):
    code=np.zeros(w.n,int); H=np.zeros((w.n,w.steps))
    for t in range(w.steps): H[:,t]=entropy(X[min(t,W)][code].astype(float)); code=(code*2*K+A[:,t].astype(int)*2+R[:,t].astype(int))%(2*K)**W
    return H
for k in ('deciding','simple surprise','lasting decline','stall only'):
    S,H=O[k][3],ent(O[k][1],O[k][0]); new,old=moments(O[k][1]); res['verdict '+k]={'notice: signal AUC':round(auc(S[new],S[old]),3),'notice: model uncertainty AUC':round(auc(H[new],H[old]),3),
     'calls to recover, minus the fixed one with most successes (negative is faster)':d(st[k]/100,st[f'fixed {bA}']/100),'calls to recover, minus the fixed one that recovers fastest':d(st[k]/100,st[f'fixed {bC}']/100),
     'success in the first 20 calls after a break vs best fixed':d(af[k],af[f'fixed {bB}']),'overall success vs best fixed':d(al[k],al[f'fixed {bA}']),'passes per 1000 tokens, minus best fixed':[round(float(v)/100,3) for v in np.ravel(sum([[x] if not isinstance(x,list) else x for x in d(pa[k],pa[f'fixed {bA}'])],[]))],'Wilcoxon p, recovery and cost-adjusted':[p(st[k],st[f'fixed {bC}']),p(pa[k],pa[f'fixed {bA}'])],'calls to recover vs wrong moment':d(st[k]/100,st[k+' wrong moment']/100),'calls to recover vs entropy rule':d(st[k]/100,st['entropy']/100),'success in first 20 calls vs wrong moment':d(af[k],af[k+' wrong moment']),'overall vs wrong moment':d(al[k],al[k+' wrong moment']),'success in first 20 calls vs entropy rule':d(af[k],af['entropy']),'overall vs entropy rule':d(al[k],al['entropy']),
     'signal by calls after break':[round(float(S[(w.breaks>0)&(w.since==j)].mean()),3) for j in range(0,25)],'success by calls after break':[round(100*float(O[k][0][(w.breaks>0)&(w.since==j)].mean()),1) for j in range(25)],'best fixed, success by calls after break':[round(100*float(O[f'fixed {bA}'][0][(w.breaks>0)&(w.since==j)].mean()),1) for j in range(25)]}
np.savez_compressed(sys.argv[3].replace('.json','')+'-runs.npz',**{k+'|'+n:o[j].astype(np.int8) for k,o in O.items() if k in (f'fixed {bA}','surprise','decline') for j,n in enumerate(('passed','tool'))},**{k+'|temperature':O[k][2].astype(np.float32) for k in ('deciding','simple surprise','lasting decline','stall only')})
a,f=st['deciding'],{x:st[f'fixed {x}'] for x in (TF,bC)}; P,G=pa['deciding'],{x:pa[f'fixed {x}'] for x in (TF,bA)}
faster={str(x):d(a/100,v/100) for x,v in f.items()}; more={str(x):[round(v/100,3) for v in (lambda q:[q[0]]+q[1])(d(P,v))] for x,v in G.items()}
ok_r=all(q[1][1]<0 for q in faster.values()) and all(np.median(a)<np.median(v) and wilcoxon(a,v).pvalue<.01 for v in f.values())
ok_p=all(q[1]>0 for q in more.values()) and all(np.median(P)>np.median(v) and wilcoxon(P,v).pvalue<.01 for v in G.values())
room=100*(al['known'].mean()-al[f'fixed {bA}'].mean())
res['DECISION']={'tuned fixed':TF,'calls to recover, deciding minus fixed (by temperature)':faster,'passes per 1000 tokens, deciding minus fixed':more,'wins recovery':bool(ok_r),'wins cost-adjusted success':bool(ok_p),'room to win, points (needs 2)':round(float(room),2),'valid':bool(room>=2),'result':'INVALID' if room<2 else 'PASS' if ok_r and ok_p else 'FAIL'}
json.dump(res,open(sys.argv[3],'w'),indent=1)
np.savez_compressed(sys.argv[3].replace('.json','')+'-draws.npz',good=w.good.astype(np.int8),since=w.since.astype(np.int16),breaks=w.breaks.astype(np.int8),p=w.p,u_choice=w.v,u_outcome=w.u)
for k,v in res.items():
    if not k.startswith('fixed') or k in (f'fixed {TF}',f'fixed {bA}',f'fixed {bC}'): print(k,v)
with open(sys.argv[3].replace('.json','')+'-by-seed.jsonl','w') as fo:
    for i in range(w.n): fo.write(json.dumps({'seed':i,'reliability':float(w.p[i]),'arms':{k:{'calls_to_recover':round(float(st[k][i]),4),'pass_rate':round(float(al[k][i]),5),'passes_per_1000_tokens':round(float(pa[k][i]),4)} for k in O}})+'\n')
