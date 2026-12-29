"""Turns the raw answers of the language model tests into one file the gate can read without extra packages.
python claims/evidence/language-model/make.py     needs numpy

One line per case: how often each learner got that case right, over all random orders. A test's first 100 cases don't count.
Some cases are scored in fewer orders than others. "level" corrects for that, so the mean over cases equals the learner's share of
right answers. A single value can therefore lie slightly below 0 or above 1.
The serotonin test redraws jobs and workplaces together, which the gate can't do, so its published figures are copied."""
import glob, gzip, json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LM = ROOT / "language-model"
LINES = []


def add(test, right, **more):
    """right: learner -> one share per case"""
    for i in range(len(next(iter(right.values())))):
        LINES.append({"test": test, "seed": i, **{k: v[i] for k, v in more.items()}, "right": {a: round(float(v[i]), 6) for a, v in right.items()}})


def level(s, k):
    """s: times right, k: times scored, per case"""
    share = s.sum() / k.sum(); return share + (s - share * k) / k.mean()


def per_case(right, order):
    n = right.shape[1]; s, k = np.zeros(n), np.zeros(n)
    for r, o in zip(right.astype(int), order.astype(int)):
        s[o[100:]] += r[100:]; k[o[100:]] += 1
    return level(s, k)


def log(pattern):
    z = np.stack([np.load(f)["log"] for f in sorted(glob.glob(str(pattern)))])
    return per_case(z[:, :, 2], z[:, :, 0])


def plain(f):
    z = np.load(f); return per_case(z["right"], z["order"])


# Dopamine beside a fixed model
D = LM / "dopamine-test/raw"
for data in ("patients", "bank"):
    add(f"dopamine {data}", {a: plain(D / f"{a}-{data}.npz") for a in ("frozen", "dopamine", "shuffled", "reward", "average", "sleep", "sleep_no_model", "bandit")})
# Dopamine inside the model's own weights, first test
add("dopamine own weights", {a: log(D / f"A-{a}-*.npz") for a in ("dopamine", "reward", "average")})
# Dopamine and sleep inside the model's own weights, fresh patients
O = LM / "own-weights-sleep/raw"
add("own weights sleep", {**{a: plain(O / f"{a}.npz") for a in ("frozen", "rival")},
                          **{a: log(O / f"{a}-*.npz") for a in ("dopamine_awake", "average_awake", "dopamine_sleep", "average_sleep", "reward_sleep")}})
# Sleep beside a fixed model: held-out messages, mean over the cells of the test
S = HERE.parent / "sleep-test/part-1/raw"


def cells(name, arms, budgets=(1, 5)):
    """The rival ran in fewer orders, so every learner is cut to the orders they share."""
    out = {}
    for a in arms:
        parts = []
        for stream in ("shift", "mixed"):
            for b in budgets:
                z = np.load(S / f"{name}-{stream}-{b}.npz"); h = z[a][:min(len(z[x]) for x in arms)].astype(int); parts.append(level((h == 1).sum(0), (h >= 0).sum(0)))
        out[a] = np.mean(parts, 0)
    return out


add("sleep bank", cells("bank-scored", ("none", "random", "surprise", "stale")))
add("sleep bank, one replay per case", cells("bank-scored", ("random", "linucb"), (1,)))
add("sleep clinc", cells("clinc", ("none", "random")))
# Late truth: one order, in the order the cases came
H = [json.loads(x) for x in (LM / "late-truth/scored.jsonl").read_text().splitlines()][100:]
quarter = np.concatenate([[q + 1] * len(x) for q, x in enumerate(np.array_split(np.arange(len(H)), 4))]).tolist()
add("late truth", {a.split(":")[0]: [h["a"][a][0] == h["y"] for h in H] for a in H[0]["a"]}, quarter=quarter)

# Serotonin: points against one well-chosen fixed patience and the like, with 99% intervals
R = json.loads((ROOT / "serotonin-patience/results.json").read_text())
for name in ("fixed patience", "wrong moments", "average opening rule"):
    p, low, high = R["SIGNAL minus"][name]; LINES.append({"test": "serotonin", "against": name, "points": p, "low": low, "high": high})

(HERE / "cases.jsonl.gz").write_bytes(gzip.compress("".join(json.dumps(x) + "\n" for x in LINES).encode(), mtime=0))
print(len(LINES), "lines")
