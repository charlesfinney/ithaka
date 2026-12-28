"""The scored run of version A, patients only. python score_a.py ARM K  -> raw/A-ARM-K.npz. Orders: seeds 9100, 9101, 9102."""
from learn import *
import warnings; warnings.filterwarnings('ignore')
if __name__=='__main__':
    arm,k=sys.argv[1],int(sys.argv[2]); torch.set_num_threads(1); p=dict(json.load(open('settings.json'))['A'][arm]); d=Data('test'); o=np.random.default_rng(9100+k).permutation(len(d.C.items)); os.makedirs('raw',exist_ok=True)
    r=np.array(run(d,o,p.pop('signal'),p.pop('rate'),seed=k,**p)); np.savez_compressed(f'raw/A-{arm}-{k}.npz',log=r,columns='case,answer,right,confidence,expected,top_choice_right',truth=d.C.y); print(arm,k,round(r[100:,2].mean(),4),flush=True)
