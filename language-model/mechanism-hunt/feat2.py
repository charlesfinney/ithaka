"""Same features as rivals.feat (last hidden state of the prompt's last token + frozen candidate scores), in one full pass. python feat2.py SPLIT PART PARTS [LIMIT]"""
from lm import *
def run(split,part,parts,limit=None):
    torch.set_num_threads(1); C=Cases(split,options()); f=safe_open(MODEL+'/model.safetensors','pt'); E=f.get_tensor('model.embed_tokens.weight')
    Ws=[layer_weights(i,f,False) for i in range(NL)]; norm=f.get_tensor('model.norm.weight').float(); head=E[C.vocab].float().T.contiguous()
    I=list(range(len(C.items)))[:limit][part::parts]; H=[];S=[]; t0=time.time()
    with torch.no_grad():
        for k,i in enumerate(I):
            z=C.items[i]; m,cs=C.geo(i); x=E[z['ids']].float(); n=z['n']
            for w in Ws: x=layer(x,w,m,cs)
            H.append(rms(x[n-1:n],norm)[0].numpy()); S.append(scores(x,z,norm,head).numpy())
            if k%50==0: print(part,k,round(time.time()-t0),flush=True)
    np.savez(f'{CACHE}/{split}-f2-{part}.npz',I=I,H=np.stack(H),S=np.array([','.join(f'{v:.4f}' for v in s) for s in S]),y=np.array(C.y)[I],c=np.array([','.join(map(str,C.items[i]['c'])) for i in I]))
if __name__=='__main__': a=sys.argv; run(a[1],int(a[2]),int(a[3]),int(a[4]) if len(a)>4 else None)
