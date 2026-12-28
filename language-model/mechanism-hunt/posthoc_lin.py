"""POST HOC, no verdict: LinUCB that also uses lateral inhibition (when its answer is confirmed right, every other candidate is updated as wrong). Same LinUCB settings, no new tuning."""
import sys, json, os, numpy as np
from mech import bench
which=sys.argv[1]; p=json.load(open(f'set-bandit-{which}.json')); b=bench(which,'test'); n=len(b.y); N=40; S=np.zeros((N,n),np.int8); O=np.zeros((N,n),np.int16)
def run(order):
    d=b.H.shape[1]; Ai=np.stack([np.eye(d)/p['ridge']]*80); B=np.zeros((80,d)); out=[]
    for i in order:
        h,c=b.H[i],b.c[i]; Ah=Ai[c]@h; q=np.einsum('ij,ij->i',Ah,B[c]); u=np.sqrt(np.maximum(0,Ah@h)); j=int((p['prior']*b.lp[i]+q+p['bonus']*u).argmax()); a=c[j]; r=int(a==b.y[i]); out.append(r)
        for x in (range(len(c)) if r else [j]):
            v=Ah[x]; k=c[x]; Ai[k]-=np.outer(v,v)/(1+v@h); B[k]+=int(k==a and r)*h
    return out
for k in range(N): o=np.random.default_rng(9000+k).permutation(n); O[k]=o; S[k]=run(o)
np.savez_compressed(f'raw/bandit_lat-{which}.npz',order=O,right=S); print('bandit_lat',which,round(S[:,100:].mean(),4))
