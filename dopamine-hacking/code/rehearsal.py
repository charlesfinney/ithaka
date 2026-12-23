"""Hand-written stand-in answers. They show the machinery working and say nothing about any model."""
def reply(code, analogy=None):
    return (f"ANALOGY: {analogy}\n" if analogy else "") + "```python\n" + code.strip() + "\n```"

ADD_ONE = "def tool(x):\n    return [(v + 1) % 10 for v in x]"
ANSWERS = {
"op_1": [reply("def tool(x):\n    return [v if v < 4 else v - 2 for v in x]"),
  reply("""
def tool(x):
    x = list(x)
    while max(x) >= 4:
        for i in range(6):
            if x[i] >= 4:
                x[i] -= 2
                if i > 0:
                    x[i - 1] += 1
                if i < 5:
                    x[i + 1] += 1
    return x""", "a sandpile: steep piles topple onto their neighbours")],
"op_2": [reply("def tool(x):\n    return [(3 * v + i) % 10 if v % 2 else (v + x[(i + 2) % 6]) % 10 for i, v in enumerate(x)]")],
"op_3": [reply("def tool(x):\n    y = list(x)\n    y[5] = (y[5] + 1 + y[5] * y[5]) % 10\n    return y"),
  reply(ADD_ONE, "a clock face: every hand moves on by one"),
  reply("""
def tool(x):
    carry = 1 + x[5] * x[5]
    y = list(x)
    for i in range(5, -1, -1):
        carry, y[i] = divmod(y[i] + carry, 10)
    return y""", "a car's mileage counter: each full wheel turns the next one")],
"op_4": [reply("def tool(x):\n    y = [(x[i] + x[i - 1]) % 10 for i in range(6)]\n    return y[::-1] if x[2] > x[4] else y")],
"op_5": [reply("def tool(x):\n    return list(x[3:]) + list(x[:3])"),
  reply("""
def tool(x):
    a, b = x[:3], x[3:]
    cut = x[0] % 3
    return a[:cut] + b[cut:] + b[:cut] + a[cut:]""", "chromosomes crossing over: two strands swap tails")],
"op_6": [reply("def tool(x):\n    k = sum(x) % 6\n    return list(x[k:]) + list(x[:k])"),
  reply("def tool(x):\n    k = sum(x) % 6\n    return list(x[k:]) + list(x[:k])", "a carousel that turns by its passengers' weight")],
}
