import json,sys,numpy as np
H=[json.loads(l) for l in open(sys.argv[1])]; n=len(H); print(n)
for a in H[0]['a']:
    c=np.array([h['a'][a][0]==h['y'] for h in H],float); print(f'{a:14s}',' '.join(f'{100*x.mean():5.1f}' for x in np.array_split(c,4)),f'| all {100*c.mean():.1f}  after 100: {100*c[100:].mean() if n>100 else 0:.1f}')
c=np.array([h['a']['none'][0]==h['y'] for h in H]); p=np.array([h['a']['none'][1] for h in H]); print('AUROC own probability',round(float((p[c][:,None]>p[~c][None]).mean()),3)); print('share right when p>=',{t:(round(float(c[p>=t].mean()),2),int((p>=t).sum())) for t in(.5,.7,.9,.97)})
