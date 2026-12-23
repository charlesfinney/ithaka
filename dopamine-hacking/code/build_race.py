"""Turn a pair of saved demo runs into one self-contained race page.

  python build_race.py              newest real pair, or the newest rehearsal if there is none
  python build_race.py WITH.jsonl WITHOUT.jsonl
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).parent
RUNS = HERE/"runs"

def load(p): return [json.loads(l) for l in Path(p).read_text("utf-8").splitlines() if l.strip()]

def newest_pair():
    done = [(p, r) for p in sorted(RUNS.glob("*.jsonl")) if "-river-" not in p.name and (r := load(p)) and r[-1]["what"] == "done" and "dopamine" in r[0]]
    for live in (True, False):
        pick = [next(((p, r) for p, r in reversed(done) if r[0]["live"] == live and r[0]["dopamine"] == d), None) for d in (True, False)]
        if all(pick): return pick
    sys.exit("No finished pair of runs found.")

pair = [(Path(a), load(a)) for a in sys.argv[1:3]] if len(sys.argv) == 3 else newest_pair()
a, b = pair[0][1][0], pair[1][1][0]
if not a["dopamine"] or b["dopamine"]: sys.exit("Give the run with dopamine first, then the run without.")
for k in ("live", "model", "seed", "cap"):
    if a[k] != b[k]: sys.exit(f"The two runs differ in {k}, so they can't be compared.")
data = json.dumps([r for _, r in pair]).replace("<", "\\u003c")
def river_for(names, live):
    """The newest finished Act 2 that used one of these two runs."""
    for p in sorted((HERE/"runs").glob("*-river-*.jsonl"), reverse=True):
        r = load(p)
        if r and r[-1]["what"] == "done" and r[0]["live"] == live and r[0]["source"] in names: return p, r
    return None, None
act2, river = river_for([p.name for p, _ in pair], a["live"])
river = json.dumps([{k: v for k, v in e.items() if k != "code"} for e in river] if river else None).replace("<", "\\u003c")
out = HERE/("race.html" if a["live"] else "race-rehearsal.html")
out.write_text((HERE/"template.html").read_text("utf-8").replace("/*DATA*/", data).replace("/*RIVER*/", river), "utf-8")
print("Real run" if a["live"] else "REHEARSAL, not a result"); print(*(p.name for p, _ in pair), sep="\n"); print("Act 2:", act2.name if act2 else "none yet"); print("Wrote", out)
