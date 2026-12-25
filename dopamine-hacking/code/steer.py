"""Question 2 of Act 3: replays the recorded tries under different ways of choosing where to stray next. Free, no AI.

  py steer.py runs/XXXX-ask-the-river.jsonl
A river is twelve rules. For each rule one of the recorded starts is drawn. Every way of steering sees the same rivers.
"""
import json, random, statistics as st, sys
from pathlib import Path
import ask_the_river as act3
from dopamine import Dopamine, Turns
from dopamine_test import Surprise
POOL, RIVERS = 24, 4000

class Greedy(Dopamine):
    """Not part of the plan written beforehand: always strays where the best try so far scored highest."""
    def choose(self, open_names): return max(open_names, key=lambda n: (self.best[n], -self.tries[n]), default=None)

WAYS = {"dopamine": Dopamine, "take turns": lambda n: Turns(n, 99), "surprise": Surprise, "best so far": Greedy}

def paths(events):
    """For each rule and start: the score of every try, 1.0 only when it passed the check."""
    out = {}
    for (arm, seed, op), tries in act3.chains(events).items():
        if arm == "ask": out.setdefault(op, {})[seed] = [1.0 if e["right"] == 1000 else min(e["score"], 0.9999) for e in tries]
    return out

def steer(way, river, pool=POOL):
    """river: rule -> list of scores. Returns tools home, strays used, strays on noise, and the order of strays."""
    guide = way(list(river)); home = set(); order = []
    for op, p in river.items():
        guide.home(op, p[0])
        if p[0] == 1.0: home.add(op)
    while len(order) < pool:
        op = guide.choose([o for o in river if o not in home and guide.tries[o] + 1 < len(river[o])])
        if op is None: break
        order.append(op); score = river[op][guide.tries[op] + 1]; guide.feel(op, score)
        if score == 1.0: home.add(op)
    return len(home), len(order), sum(o in act3.NOISE for o in order), order

def compare(all_paths, pool=POOL, rivers=RIVERS):
    rng, got = random.Random(2026), {w: [] for w in WAYS}
    for _ in range(rivers):
        river = {op: rng.choice(list(starts.values())) for op, starts in sorted(all_paths.items())}
        for w, way in WAYS.items(): got[w].append(steer(way, river, pool)[:3])
    out = {w: {"home": round(st.mean(g[0] for g in v), 3), "strays": round(st.mean(g[1] for g in v), 2), "noise": round(st.mean(g[2] for g in v), 2)} for w, v in got.items()}
    out["dopamine minus take turns"] = round(st.mean(a[0] - b[0] for a, b in zip(got["dopamine"], got["take turns"])), 3)
    return out

if __name__ == "__main__":
    p = paths([json.loads(l) for l in Path(sys.argv[1]).read_text("utf-8").splitlines()])
    print("starts per rule:", {o: len(v) for o, v in sorted(p.items())}); r = compare(p)
    for w in WAYS: print(f"  {w:11} {r[w]['home']:.2f} tools home of 10 that can be learned   strays used {r[w]['strays']:4.1f} of {POOL}   on noise {r[w]['noise']:.1f}")
    d = r["dopamine minus take turns"]; print(f"Dopamine minus taking turns: {d:+.2f} tools. " + ("Dopamine wins." if d >= 1 else "Dopamine loses." if d <= -1 else "A tie, by the rule set beforehand."))
