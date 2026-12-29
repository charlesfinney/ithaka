"""Task and scoring. The model writes one SQL query for a question about a table (WikiSQL, public).
Right: the query runs and returns the same values as the reference query. Everything else is wrong. Nobody judges the text."""
import sqlite3, re, time, numpy as np, pyarrow.parquet as pq
DATA='/tmp/w'; AGG=['','MAX','MIN','COUNT','SUM','AVG']; OP=['=','>','<']
q=lambda s:'"'+s.replace('"','""')+'"'
def num(v):
    try: return float(str(v).replace(',',''))
    except ValueError: return None
def database(t):
    c=sqlite3.connect(':memory:'); c.execute('CREATE TABLE t ('+', '.join(q(h)+(' REAL' if y=='real' else ' TEXT COLLATE NOCASE') for h,y in zip(t['header'],t['types']))+')')
    c.executemany('INSERT INTO t VALUES ('+','.join('?'*len(t['header']))+')',[[(num(v) if num(v) is not None else v) if y=='real' else v for v,y in zip(r,t['types'])] for r in t['rows']])
    c.set_authorizer(lambda a,*_: sqlite3.SQLITE_OK if a in (sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION) else sqlite3.SQLITE_DENY); return c
def run(c,sql,args=()):
    end=time.time()+1; c.set_progress_handler(lambda: time.time()>end,10000)
    try: rows=c.execute(sql,args).fetchmany(2000)
    except (sqlite3.Error,sqlite3.Warning,ValueError,OverflowError): return None
    n=lambda v: v.strip().lower() if isinstance(v,str) else round(float(v),3) if isinstance(v,(int,float)) else v
    return sorted((tuple(map(n,r)) for r in rows),key=repr)
def reference(r):
    t,s=r['table'],r['sql']; h=t['header']; col=q(h[s['sel']]); a=AGG[s['agg']]; w=[];v=[]
    for i,o,x in zip(*(s['conds'][k] for k in ('column_index','operator_index','condition'))):
        if o>2: return None
        w.append(f'{q(h[i])} {OP[o]} ?'); v.append(num(x) if t['types'][i]=='real' and num(x) is not None else x)
    return f"SELECT {a+'('+col+')' if a else col} FROM t"+(' WHERE '+' AND '.join(w) if w else ''),v
def clean(text):
    m=re.search(r'```(?:sql\w*)?\s*(.*?)(?:```|$)',text,re.S|re.I); return (m.group(1) if m else text).strip()
def right(r,text):
    c=database(r['table']); y=run(c,clean(text)); g=run(c,*reference(r)); c.close(); return int(y is not None and y==g)
def usable(r):
    h=r['table']['header']; x=reference(r)
    if x is None or len({a.lower() for a in h})<len(h) or len(h)>12 or not all(a.strip() for a in h): return False
    try: c=database(r['table']); g=run(c,*x)
    except sqlite3.Error: return False
    return bool(g) and all(v is not None for a in g for v in a) and len(r['question'])<300
def cases(split,n,seed=0):
    """n random usable questions, at most one per table, so that no table is seen twice"""
    R=pq.read_table(f'{DATA}/{split}.parquet').to_pylist(); out=[]; seen=set()
    for i in np.random.default_rng(seed).permutation(len(R)):
        r=R[i]
        if r['table']['id'] in seen or not usable(r): continue
        seen.add(r['table']['id']); r['row']=int(i); out.append(r)
        if len(out)==n: break
    return out
SYSTEM='You write SQLite queries. Answer with one query and nothing else.'
def ask(r): return 'Table t: '+', '.join(f'{q(h)} {"REAL" if y=="real" else "TEXT"}' for h,y in zip(r['table']['header'],r['table']['types']))+'\nQuestion: '+r['question']
def prompt(r,shots=()):
    s=f'<|im_start|>system\n{SYSTEM}<|im_end|>\n'
    for a,b in shots: s+=f'<|im_start|>user\n{a}<|im_end|>\n<|im_start|>assistant\n{b}<|im_end|>\n'
    return s+f'<|im_start|>user\n{ask(r)}<|im_end|>\n<|im_start|>assistant\n'
