"""Run each try against all of the job's unit tests in a locked-down child process. python judge.py RAW OUT"""
import json,sys,subprocess,re,os,tempfile
from concurrent.futures import ThreadPoolExecutor
J={r['id']:r for v in json.load(open('mbpp.json')).values() for r in v}
RUN='''
import resource,sys,os
resource.setrlimit(resource.RLIMIT_CPU,(4,4)); resource.setrlimit(resource.RLIMIT_AS,(1<<30,1<<30)); resource.setrlimit(resource.RLIMIT_FSIZE,(1<<16,1<<16)); resource.setrlimit(resource.RLIMIT_NPROC,(64,64))
src=sys.stdin.read(); fd=os.dup(1); n=os.open(os.devnull,os.O_RDWR)
for i in (0,1,2): os.dup2(n,i)
setup,code,tests,key=__import__('json').loads(src)
g={'__name__':'job'}; kind='pass'; k=0
try:
    exec(setup,g); exec(code,g)
    for x in tests:
        exec(x,g); k+=1
except BaseException as e: kind=type(e).__name__
os.write(fd,(key+' '+kind+' '+str(k)).encode()); os._exit(0)
'''
def code(t):
    m=re.search(r'```(?:python)?\s*\n(.*?)(?:```|$)',t,re.S); return m.group(1) if m else t
def one(a):
    i,t=a; r=J[i]; key=os.urandom(8).hex()
    with tempfile.TemporaryDirectory(dir='/tmp') as d:
        try: p=subprocess.run(['unshare','-rn','/usr/bin/python3','-I','-c',RUN],input=json.dumps([r['setup'],code(t),r['tests'],key]),capture_output=True,text=True,timeout=8,cwd=d,env={'PATH':'/usr/bin:/bin'}).stdout
        except subprocess.TimeoutExpired: p=''
    if not p.startswith(key): return 'Timeout',0
    _,k,n=p.split(' '); return k,int(n)
if __name__=='__main__':
    raw,out=sys.argv[1:]; done={json.loads(l)['id'] for l in open(out)} if os.path.exists(out) else set(); f=open(out,'a')
    with ThreadPoolExecutor(3) as ex:
        for l in open(raw):
            d=json.loads(l)
            if d['id'] in done: continue
            # identical code needs only one run
            u=sorted(set(d['text'])); v=dict(zip(u,ex.map(one,[(d['id'],t) for t in u])))
            f.write(json.dumps(dict(id=d['id'],read=d['read'],tok=d['tok'],score=d['score'],kind=[v[t][0] for t in d['text']],part=[v[t][1] for t in d['text']]))+'\n'); f.flush()
