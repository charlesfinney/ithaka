"""Fresh patients: the full public DDXPlus test part (huggingface.co/datasets/aai530-group6/ddxplus), minus every patient StreamBench used.
StreamBench words each finding in short English; the full set uses codes. Patients that sit in both sets give the dictionary. Output: ddx-fresh.parquet, 21 patients for each of 49 diseases."""
import sys, csv, ast, collections
from lm import *
import pyarrow as pa
src=sys.argv[1]; csv.field_size_limit(10**9); key=lambda a,s,d,p:(int(a),s,p,tuple(round(x[1],10) for x in d)); K={}
SB=[r for s in ('validate','test') for r in load(s)]
for r in SB: K.setdefault(key(r['AGE'],r['SEX'],r['DIFFERENTIAL_DIAGNOSIS'],r['PATHOLOGY']),[]).append(r)
full=[]; pairs=[]
for f in ('test','validate'):
    for r in csv.DictReader(open(f'{src}/{f}.csv')):
        d=ast.literal_eval(r['DIFFERENTIAL_DIAGNOSIS']); k=key(r['AGE'],r['SEX'],d,r['PATHOLOGY']); e=ast.literal_eval(r['EVIDENCES'])
        if k in K: pairs.append((e,K[k][0],k))
        elif f=='test': full.append((r,d,e))
print('StreamBench patients',len(SB),'found in the full set',len(pairs),'left',len(full))
cnt=collections.Counter(p[2] for p in pairs); U=[(e,r) for e,r,k in pairs if cnt[k]==1 and len(K[k])==1 and len(r['DIFFERENTIAL_DIAGNOSIS'])>=3]
print('certain matches',len(U),'same number of findings',sum(len(e)==len(r['EVIDENCES']) for e,r in U))
co=collections.defaultdict(collections.Counter); n=collections.Counter(); m=collections.Counter()
for e,r in U:
    s=set(r['EVIDENCES'])
    for c in set(e): n[c]+=1; co[c].update(s)
    m.update(s)
D={c:max((2*k/(n[c]+m[p]),p) for p,k in co[c].items()) for c in n}
W=[(c,round(v[0],3),v[1],n[c]) for c,v in D.items() if v[0]<.97]; print('codes',len(D),'weak',len(W),W[:20])
json.dump({c:v for c,v in D.items()},open(f'{src}/dict.json','w')); print(U[0][0],U[0][1]['EVIDENCES'],U[0][1]['EVIDENCES_ENG'])
ph=collections.defaultdict(collections.Counter); n=collections.Counter(); m=collections.Counter()   # code -> English phrase, where StreamBench has one
for e,r,k in pairs:
    if cnt[k]!=1 or len(K[k])!=1 or len(r['DIFFERENTIAL_DIAGNOSIS'])<3: continue
    s=set(r['EVIDENCES_ENG']); b={c for c in e}|{c.split('_@_')[0] for c in e}
    for c in b: n[c]+=1; ph[c].update(s)
    m.update(s)
P={}
for p in m:
    v,c=max((2*ph[c][p]/(n[c]+m[p]),c) for c in n if ph[c][p]); P.setdefault(c,p) if v>=.85 else print('phrase without a code:',p,round(v,2),m[p])
rng=np.random.default_rng(2026); by=collections.defaultdict(list); known=set(D)
seen={(r['AGE'],r['SEX'],tuple(sorted(r['EVIDENCES']))) for r in SB}
for i in rng.permutation(len(full)):
    r,d,e=full[i]
    if len(by[r['PATHOLOGY']])>=20 or not set(e)<=known: continue
    c=[D[x][1] for x in e]; q=(int(r['AGE']),r['SEX'],tuple(sorted(c)))
    if q in seen: continue
    seen.add(q); eng=list(dict.fromkeys(P[y] for x in e for y in (x,x.split('_@_')[0]) if y in P)); by[r['PATHOLOGY']].append(dict(AGE=int(r['AGE']),SEX=r['SEX'],EVIDENCES=repr(c),EVIDENCES_ENG=repr(eng),DIFFERENTIAL_DIAGNOSIS=repr(d),PATHOLOGY=r['PATHOLOGY']))
out=[x for v in by.values() for x in v]; pq.write_table(pa.Table.from_pylist(out),f'{DATA}/ddx-fresh.parquet'); names={o for r in SB for o in cands(r)}; print('fresh patients',len(out),'diseases',len(by),'unknown names',{x[0] for r in out for x in ast.literal_eval(r['DIFFERENTIAL_DIAGNOSIS'])}-names)
F=load('fresh'); print(text(F[0]),'|',F[0]['PATHOLOGY']); print('findings in words: fresh',np.mean([len(r['EVIDENCES_ENG']) for r in F]),'StreamBench',np.mean([len(r['EVIDENCES_ENG']) for r in SB]))
bad=0
for e,r,k in pairs:
    if cnt[k]==1 and len(K[k])==1 and len(r['DIFFERENTIAL_DIAGNOSIS'])>=3: bad+=set(P[y] for x in e for y in (x,x.split('_@_')[0]) if y in P)!=set(r['EVIDENCES_ENG'])
print('patients whose wording comes out differently from StreamBench:',bad,'of',len(U))
