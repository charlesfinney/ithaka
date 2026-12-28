"""Plain random straying: no memory of what is mastered, no preference for recent skills. Only its share is tuned."""
import json
from tune import *
L = [dict(kappa=k, rest=r) for k in K for r in R]; H = json.load(open("tuning.json"))["home"]
def one(s): w = make(s); return [go(w, "random", vec(**H, **v), s)[1][30:].mean() for v in L]
if __name__ == "__main__":
    go(make(1), "none", vec(), 1)
    with Pool(4) as P: m = np.mean(P.map(one, range(2100, 2200)), 0)
    print(L[m.argmax()], m.round(3)); json.dump(L[int(m.argmax())], open("plain.json", "w"))
