"""The stream of cases and the memories. No model needed to import."""
import numpy as np, pyarrow.parquet as pq
from collections import Counter
import ast
def load(split,data):
    R=pq.read_table(f'{data}/ddx-{split}.parquet').to_pylist()
    for r in R:
        for k in ('EVIDENCES','EVIDENCES_ENG','DIFFERENTIAL_DIAGNOSIS'): r[k]=ast.literal_eval(r[k]) if isinstance(r[k],str) else r[k]
    return R
def short(r): return f"{'Female' if r['SEX']=='F' else 'Male'}, {r['AGE']}: "+'; '.join(dict.fromkeys(r['EVIDENCES_ENG']))
class Sim:
    """similarity of patients: cosine of idf-weighted evidence codes"""
    def __init__(s,R):
        df=Counter(e for r in R for e in set(r['EVIDENCES'])); v={e:i for i,e in enumerate(sorted(df))}; X=np.zeros((len(R),len(v)),np.float32)
        for i,r in enumerate(R):
            for e in set(r['EVIDENCES']): X[i,v[e]]=np.log(len(R)/df[e])+.1
        X/=np.linalg.norm(X,axis=1,keepdims=True); s.S=X@X.T
def message(R,q,ex,options,tag=False):
    t=''
    if ex:
        t='Earlier patients:\n'+''.join(f"Patient: {short(R[i])}\nDiagnosis: {options[a]}{' (not confirmed)' if tag and not c else ''}\n\n" for i,a,c in ex)
    return t+'New patient: '+short(R[q])+'\nDiagnosis?'
