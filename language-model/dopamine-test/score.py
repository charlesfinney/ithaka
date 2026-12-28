"""The scored run of version B. python score.py ARM patients|bank  -> raw/ARM-DATA.npz: right (1) or wrong (0) for every order and case. 40 orders, seeds 9000-9039."""
from tune import *
if __name__=='__main__':
    arm,which=sys.argv[1:3]; b=bench(which,arm,'test'); n=len(b.y); p=json.load(open('settings.json'))['B'][which].get(arm,{}); D=dict(rate=0,prior=0,bonus=0,decay=0,penalty=0,ridge=1); os.makedirs('raw',exist_ok=True)
    N=40; O=np.zeros((N,n),np.int16); G=np.zeros((N,n),np.int8); S=np.zeros((N,n),np.int8)
    for k in range(N):
        o=np.random.default_rng(9000+k).permutation(n); r=play(b,arm,o,{**D,**p},seed=k); O[k]=o; G[k]=[x[1] for x in r]; S[k]=[x[2] for x in r]
    np.savez_compressed(f'raw/{arm}-{which}.npz',order=O,answer=G,right=S,truth=b.y); print(arm,which,round(S[:,100:].mean(),4),flush=True)
