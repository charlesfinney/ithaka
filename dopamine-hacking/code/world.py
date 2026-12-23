"""Six hidden operations for the DEMO only. None may be reused in the real experiment.

Each turns a list of 6 digits (0 to 9) into another list of 6 digits.
Three follow a mechanism from some distant field, three are arbitrary rules.
The model sees neither these names nor the fact that there are two kinds.
"""
import random

SIZE = 6

def topple(x):
    """Sandpile: a pile of 4 or more sheds one grain to each side; edges lose grains."""
    x = list(x)
    while max(x) >= 4:
        for i in range(SIZE):
            if x[i] >= 4:
                x[i] -= 2
                if i > 0: x[i-1] += 1
                if i < SIZE-1: x[i+1] += 1
    return x

def odometer(x):
    """Mileage counter: drives on by 1 + the last digit squared, carrying to the left."""
    n = int("".join(map(str, x))) + 1 + x[-1]**2
    return [int(c) for c in str(n % 10**SIZE).zfill(SIZE)]

def crossover(x):
    """Genetics: the two halves swap tails at a point set by the first digit."""
    a, b = list(x[:3]), list(x[3:])
    cut = x[0] % 3
    return a[:cut] + b[cut:] + b[:cut] + a[cut:]

def plain_a(x):
    return [(3*v + i) % 10 if v % 2 else (v + x[(i+2) % SIZE]) % 10 for i, v in enumerate(x)]

def plain_b(x):
    out = [(x[i] + x[i-1]) % 10 for i in range(SIZE)]
    return out[::-1] if x[2] > x[4] else out

def plain_c(x):
    k = sum(x) % SIZE
    y = list(x[k:]) + list(x[:k])
    if x[0] == x[5]: y[0] = 9 - y[0]      # seldom happens
    return y

HIDDEN = {
    "op_1": ("patterned", topple), "op_2": ("plain", plain_a), "op_3": ("patterned", odometer),
    "op_4": ("plain", plain_b), "op_5": ("patterned", crossover), "op_6": ("plain", plain_c),
}

def random_list(rng):
    return [rng.randrange(10) for _ in range(SIZE)]

def apply_chain(names, x):
    for n in names:
        x = HIDDEN[n][1](x)
    return x

def examples(name, rng, n=20):
    xs = [random_list(rng) for _ in range(n)]
    return [(x, HIDDEN[name][1](x)) for x in xs]

def check_inputs(rng, n=1000):
    """Lists reached after 0 to 3 operations, in equal parts."""
    return [apply_chain([rng.choice(list(HIDDEN)) for _ in range(i*4//n)], random_list(rng)) for i in range(n)]

def problems(depth, rng, n=100):
    out = []
    for _ in range(n):
        x = random_list(rng); names = [rng.choice(list(HIDDEN)) for _ in range(depth)]
        out.append((x, names, apply_chain(names, x)))
    return out
