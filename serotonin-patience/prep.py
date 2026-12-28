import pyarrow.parquet as pq,json
o={}
for s in ['train','test','validation','prompt']:
    o[s]=[dict(id=r['task_id'],text=r['text'],tests=r['test_list'],setup=r['test_setup_code']) for r in pq.read_table(f'data/{s}.parquet').to_pylist()]
print({k:len(v) for k,v in o.items()}); json.dump(o,open('mbpp.json','w'))
