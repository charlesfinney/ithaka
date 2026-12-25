"""Tests every kept tool of a finished run on all 1,000,000 possible lists. Free, no AI. The tools run inside the jail.

  py every_list.py runs/XXXX-ask-the-river.jsonl
"""
import hashlib, json, sys
from concurrent.futures import ThreadPoolExecutor
import ask_the_river as act3, jail
RUNNER = r'''
import sys, json, builtins, hashlib
job = json.loads(sys.stdin.read()); space = {"__builtins__": {n: getattr(builtins, n) for n in job["builtins"]}}
exec(compile(job["code"], "tool", "exec"), space); tool, h = space["tool"], hashlib.sha256()
for n in range(job["from"], job["to"]):
    y = tool([int(c) for c in f"{n:06d}"])
    h.update(bytes(y) if type(y) is list and len(y) == 6 else b"wrong")
sys.stdout.write(h.hexdigest())
'''
PART = 125_000
def truth(op, a, b):
    h = hashlib.sha256()
    for n in range(a, b): h.update(bytes(act3.KNOWN[op]([int(c) for c in f"{n:06d}"])))
    return h.hexdigest()
def check(job):
    code, a, right = job; jail.read_strictly(code)
    rc, out, err = jail.run_raw(RUNNER, json.dumps({"code": code, "from": a, "to": a + PART, "builtins": jail.BUILTINS})); return rc == 0 and out == right
if __name__ == "__main__":
    C = act3.chains([json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]); kept = {k: v[-1]["code"] for k, v in C.items() if v[-1]["right"] == 1000}
    right = {(op, a): truth(op, a, a + PART) for op in act3.KNOWN for a in range(0, 1_000_000, PART)}
    jobs = [(k, a) for k in kept for a in range(0, 1_000_000, PART)]; good = {k: 0 for k in kept}
    with ThreadPoolExecutor(6) as pool:
        for (k, a), ok in zip(jobs, pool.map(lambda j: check((kept[j[0]], j[1], right[j[0][2], j[1]])), jobs)): good[k] += ok
    for arm in act3.ROUNDS:
        mine = {k: g for k, g in good.items() if k[0] == arm}; print(f"{arm}: {sum(g == 8 for g in mine.values())} of {len(mine)} kept tools are right on all 1,000,000 lists", [k for k, g in mine.items() if g < 8] or "")
