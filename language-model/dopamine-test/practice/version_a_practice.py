import sys,json; sys.path.insert(0,'/mnt/project-files/neuro-llm/dopamine-test')
from learn import *
import warnings; warnings.filterwarnings("ignore")
torch.set_num_threads(1); k=dict(a.split('=') for a in sys.argv[2:]); n=int(k.pop('n',700)); sd=int(k.pop('o',0)); K=int(k.pop('K',2)); rate=float(k.pop('rate')); k={a:float(b) for a,b in k.items()}
d=Data('validate'); o=np.random.default_rng(sd).permutation(len(d.C.items))[:n]; t=time.time(); a=np.array(run(d,o,sys.argv[1],rate,K=K,**k))
print(' '.join(sys.argv[1:]),'| after100',round(float(a[100:,2].mean()),3),'quarters',[round(float(x[:,2].mean()),3) for x in np.array_split(a,4)],'greedy',round(float(a[100:,5].mean()),3),'exp',round(float(a[:,4].mean()),2),'conf',round(float(a[:,3].mean()),2),'s',round((time.time()-t)/n,2),flush=True)
