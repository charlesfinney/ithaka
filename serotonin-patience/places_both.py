"""Workplaces and the policies' settings grids."""
import numpy as np
from sim_both import *
B=200000.; NO=np.zeros(1); KEEP=200
def places(seed,k):
    """k workplaces; every second one changes once, at a random moment, without warning"""
    r=np.random.default_rng(seed); out=[]
    for i in range(k):
        h=r.uniform(0,1,2); e=np.exp(r.uniform(np.log(50),np.log(6000),2)); cut=r.uniform(.3,.7)
        if i%2==0: h[1]=h[0]; e[1]=e[0]
        out.append((h,e,1.2,cut))
    return out
def halves(D,ix):
    s=D['P'].sum(1)[ix]; o=np.argsort(s,kind='stable'); return ix[o[:len(ix)//2]],ix[o[len(ix)//2:]]
def ev(D,W,hard,easy,pl,c,lives,base,yoke=NO,trace=NO):
    pol,a,b,w,m=c
    return np.mean([life(D['P'],D['T'],D['R'],D['A'],D['S'],D['Q'],hard,easy,pl[0],pl[1],pl[2],pl[3]*B,B,W,pol,float(a),float(b),float(w),float(m),yoke,base+i,trace) for i in range(lives)])
FIX=[(1,1/x,0,1,1) for x in np.geomspace(80,30000,40)]
GRID={'fixed patience':FIX,'fixed tries':[(0,k,0,1,1) for k in range(1,25)],
 'cost rule':[(3,a,b,1,1) for a in np.geomspace(.2,6,18) for b in (0,.003,.01,.03,.1,.2,.3)],
 'opening rule':[(5,a,b,1,1) for a in (0,.1,.2,.3,.4,.55,.7,.85,1,1.2,1.5,2,3) for b in (0,50,100,150,200,300,400,600,800)],
 'average opening rule':[(8,a,b,w,1) for a in (.3,.4,.55,.7,.85,1,1.2,1.5,2) for b in (0,50,100,200,400) for w in (0,.03,.1,.2)],
 'bandit':[(6,a,0,1,1) for a in np.geomspace(.01,2,20)],
 'SIGNAL':[(2,1/x,b,w,m) for x in (500,750,1100,1700,2500) for b in (0,.003,.01,.03,.1,.2) for w in (.5,.75,1) for m in (1,3)],
 'foresight':[(7,a,b,1,m) for a in (.5,.65,.8,1,1.2) for b in (0,.01,.03,.1) for m in (1,3,10,30)]}
