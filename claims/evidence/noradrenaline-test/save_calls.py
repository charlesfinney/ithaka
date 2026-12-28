"""After the scored run: save the chosen tool of every call for the deciding arm and for the fixed temperature tuned in practice.
python save_calls.py SIMULATOR_FOLDER T-scored.npy settings.json scored-calls.npz SEED"""
import sys,json
sys.path.insert(0,sys.argv[1])
from world import *
X=np.load(sys.argv[2]); c=json.load(open(sys.argv[3])); w=World(3000,240,int(sys.argv[5]))
a=run(X,w,dict(c['rules']['deciding'])); b=run(X,w,dict(kind='fixed',T0=c['tuned fixed temperature']))
np.savez_compressed(sys.argv[4],ne_tool=a[1].astype(np.int8),fixed_tool=b[1].astype(np.int8),ne_temperature=a[2],ne_signal=a[3])
