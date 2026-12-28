"""Scored run on a test file. python confirm.py MECH patients|bank SETTINGS.json -> raw/MECH-DATA.npz (40 orders, seeds 9000-9039)"""
import sys, json, os, numpy as np
from mech import bench, play
mech,which,sf=sys.argv[1:4]; p=json.load(open(sf)); b=bench(which,'test'); n=len(b.y); N=40; S=np.zeros((N,n),np.int8); O=np.zeros((N,n),np.int16)
for k in range(N):
    o=np.random.default_rng(9000+k).permutation(n); r=play(b,mech,o,p,seed=k); O[k]=o; S[k]=[x[2] for x in r]
os.makedirs('raw',exist_ok=True); np.savez_compressed(f'raw/{mech}-{which}.npz',order=O,right=S); print(mech,which,round(S[:,100:].mean(),4),flush=True)
