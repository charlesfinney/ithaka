"""The scored run: python score.py PART (0, 1: learners, two orders each; 2: rivals, all orders; 3: the untouched model, with and without advice)"""
from live import *
if __name__=='__main__':
    torch.set_num_threads(int(os.environ.get('T','4'))); S=json.load(open('settings.json')); part=int(sys.argv[1]); C=cases('test',400,seed=1); os.makedirs('raw',exist_ok=True)
    learn=[n for n in S if S[n]['signal'] in ('dopamine','reward','average')]; riv=[n for n in S if S[n]['signal']=='examples']; still=[n for n in S if S[n]['signal']=='frozen']
    K=[dict(S[n],name=n,order=9300+o) for o in ([0,1],[2,3],range(4),[0])[part] for n in (learn,learn,riv,still)[part]]
    go(C,K,f'raw/part-{part}.json')
