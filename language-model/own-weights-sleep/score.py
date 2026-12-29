"""python score.py LEARNER ORDER -> raw/LEARNER-ORDER.npz (own weights), or: python score.py rival 0 (all 40 orders), after the settings are public."""
from sleep import *
import warnings; warnings.filterwarnings('ignore')
if __name__=='__main__':
    a,k=sys.argv[1],int(sys.argv[2]); p=dict(json.load(open('settings.json'))[a]); os.makedirs('raw',exist_ok=True); order=lambda k,n:np.random.default_rng(9200+k).permutation(n)
    if a=='rival':
        from bandit import *
        b=Bench('fresh'); n=len(b.y); O=np.stack([order(k,n) for k in range(40)]); S=np.stack([bandit2(b,o,**p) for o in O]).astype(np.int8); fz=np.array([b.c[i][b.lp[i].argmax()]==b.y[i] for i in range(n)]).astype(np.int8)
        np.savez_compressed('raw/rival.npz',order=O.astype(np.int16),right=S); np.savez_compressed('raw/frozen.npz',order=O[:4].astype(np.int16),right=fz[O[:4]]); print('rival',S[:,100:].mean().round(4),'frozen',fz.mean().round(4))
    else:
        torch.set_num_threads(1); d=Data('fresh'); o=order(k,len(d.C.items)); r=np.array(live(d,o,seed=k,**p)); np.savez_compressed(f'raw/{a}-{k}.npz',log=r,columns='case,answer,right,confidence,expected'); print(a,k,round(r[100:,2].mean(),4),flush=True)
