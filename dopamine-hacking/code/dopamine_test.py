"""Does the dopamine rule spend strays better? A free simulation with invented learners, so it says nothing about real models.

learner  improves a little with each stray, then solves the rule      flat    never improves
noisy    scores at random and never solves it (the noisy TV)          sudden  no progress at all, then solves it in one jump
"""
import random, statistics as st
from dopamine import Dopamine, Turns
POOL, RULES, WORLDS = 18, 6, 4000

class Surprise(Dopamine):
    """Chases whatever changed most, learning or not."""
    def __init__(self, names): super().__init__(names); self.last = {}; self.jump = {n: 1.0 for n in names}
    def home(self, name, score): super().home(name, score); self.last[name] = score
    def feel(self, name, score):
        self.jump[name] = abs(score - self.last[name]); self.last[name] = score; return super().feel(name, score)
    def choose(self, open_names): return max(open_names, key=lambda n: (self.jump[n], -self.tries[n]), default=None)

def world(kinds, seed):
    r = random.Random(seed); rules = {}
    for i in range(RULES):
        kind = r.choice(kinds); start = r.uniform(.1, .6); path = [start]
        for _ in range(POOL):
            if kind == "learner": path.append(min(1.0, path[-1] + r.uniform(.1, .3)))
            elif kind == "flat": path.append(start)
            elif kind == "noisy": path.append(r.uniform(.1, .9))
            else: path.append(1.0 if r.random() < .15 else start)
        rules[i] = (kind, path)
    return rules

def run(policy, rules):
    for n, (_, p) in rules.items(): policy.home(n, p[0])
    solved, used, noise = set(), 0, 0
    while used < POOL:
        n = policy.choose([k for k in rules if k not in solved])
        if n is None: break
        used += 1; kind, path = rules[n]; noise += kind == "noisy"
        score = path[policy.tries[n] + 1]; policy.feel(n, score)
        if score >= 1: solved.add(n)
    return len(solved), used, noise

POLICIES = {"three each": lambda n: Turns(n, 3), "take turns": lambda n: Turns(n, POOL), "surprise": Surprise, "dopamine": Dopamine}
if __name__ == "__main__":
    for title, kinds in (("Mixed: learner, flat, noisy", ["learner", "flat", "noisy"]), ("Everything", ["learner", "flat", "noisy", "sudden"]),
                         ("Sudden jumps and flat only (dopamine should lose)", ["sudden", "flat"])):
        print("\n" + title); base = None; got = {}
        for name, make in POLICIES.items():
            got[name] = [run(make(range(RULES)), world(kinds, s)) for s in range(WORLDS)]
            s, u, z = (st.mean(x[i] for x in got[name]) for i in range(3))
            print(f"  {name:11} solved {s:.2f} of 6   strays used {u:4.1f}   on noise {z/u:5.1%}   solved per 10 strays {10*s/u:.2f}")
        for rival in ("three each", "take turns"):
            d = [a[0]-b[0] for a, b in zip(got["dopamine"], got[rival])]
            print(f"  dopamine minus {rival}: {st.mean(d):+.2f} rules (95% range of the mean ±{1.96*st.stdev(d)/WORLDS**.5:.2f})")
