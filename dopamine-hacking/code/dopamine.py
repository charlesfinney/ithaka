"""A dopamine-like signal that decides where to stray next.

An analogy, not a model of the brain. Reward is learning progress: how much a try beats the best so far.
Dopamine is the surprise in that reward: progress minus what was expected. Wanting is the running expectation.
Settings were fixed on 23 Dec 2026 before the first test and not tuned afterwards.
"""
HOPE = 0.30        # wanting before anything is known
RATE = 0.50        # how fast wanting follows dopamine
GIVE_UP = 0.05     # below this, stop straying for a rule (three dry strays in a row from a fresh start)

class Dopamine:
    def __init__(self, names): self.want = {n: HOPE for n in names}; self.best = {n: 0.0 for n in names}; self.tries = {n: 0 for n in names}
    def home(self, name, score): self.best[name] = max(self.best[name], score)
    def feel(self, name, score):
        """Take in one stray's score (0 to 1). Returns progress and the dopamine signal."""
        progress = max(0.0, score - self.best[name]); signal = progress - self.want[name]
        self.want[name] += RATE*signal; self.best[name] = max(self.best[name], score); self.tries[name] += 1
        return progress, signal
    def choose(self, open_names):
        live = [n for n in open_names if self.want[n] >= GIVE_UP]
        return max(live, key=lambda n: (self.want[n], -self.tries[n]), default=None)

class Turns(Dopamine):
    """The comparison: the same bookkeeping, but every rule simply gets the same number of strays."""
    def __init__(self, names, each): super().__init__(names); self.each = each
    def choose(self, open_names):
        live = [n for n in open_names if self.tries[n] < self.each]
        return min(live, key=lambda n: self.tries[n], default=None)
