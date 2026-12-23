"""Free tests for Act 2. No internet, no cost.  python test_river.py"""
import io, json, sys, tempfile, contextlib
from pathlib import Path
import river, rehearsal, stray

GOOD = {op: stray.parse(a[-1])[0] for op, a in rehearsal.ANSWERS.items() if op not in ("op_2", "op_4", "op_6")}
GOOD |= {op: stray.parse(rehearsal.ANSWERS[op][0])[0] for op in ("op_2", "op_4")}

def act(tools, ask=None, live=False):
    """Run Act 2 on made-up Act 1 tools and return its events."""
    with tempfile.TemporaryDirectory() as d:
        river.HERE = Path(d); src = Path(d)/"one.jsonl"
        e = [{"what": "start", "live": live, "model": stray.MODELS["deepseek"][0], "seed": 2026, "dopamine": True}]
        for op in tools: e += [{"what": "checked", "op": op, "code": GOOD[op]}, {"what": "home", "op": op}]
        src.write_text("\n".join(map(json.dumps, e + [{"what": "done"}])), "utf-8")
        old = river.Rehearsal.ask
        if ask: river.Rehearsal.ask = ask
        sys.argv = ["river.py", str(src)]
        try:
            with contextlib.redirect_stdout(io.StringIO()): river.main()
        finally: river.Rehearsal.ask = old
        return [json.loads(l) for l in next((Path(d)/"runs").glob("*.jsonl")).read_text("utf-8").splitlines()]

def of(ev, what, **k): return [e for e in ev if e["what"] == what and all(e.get(a) == b for a, b in k.items())]

ev = act(sorted(GOOD)); P = ev[0]["plan"]
for a in river.AGENTS:                                                   # same tasks for everyone
    assert len(of(ev, "day", agent=a)) == len(of(ev, "day", agent="never")), a
assert not of(ev, "forgot", agent="never")
assert not [e for e in of(ev, "forgot", agent="trust") if e["op"] not in P["turned"]], "forgot a healthy or rare tool"
assert of(ev, "returned", agent="trust", op=P["back"]), "the old tool did not come back off the shelf"
assert of(ev, "forgot", agent="unused", op=P["rare"])
assert all(e["wrong"] == 0 for e in of(ev, "day") if e["day"] < river.TURN)
print("full run ok")

for n in (1, 2, 3):
    ev = act(sorted(GOOD)[:n]); assert ev[-1]["complete"]; assert of(ev, "forgot", agent="trust")
print("small libraries ok")

ev = act(sorted(GOOD), lambda s, *a: "I don't know")                     # the model never finds the new rule
assert of(ev, "gave_up", agent="trust") and of(ev, "returned", agent="trust", op=P["back"]) and ev[-1]["complete"]
late = [e for e in of(ev, "day", agent="trust") if e["day"] > river.TURN + 1 and e["wrong"]]
assert all(e["op"] == P["back"] or e["op"] not in P["turned"] for e in late), "kept answering wrongly after giving up"
print("failed relearning ok")

ev = act(sorted(GOOD), lambda s, *a: "```python\nimport os\ndef tool(x):\n    return x\n```")
assert not [e for e in of(ev, "try") if e["right"]]; print("unsafe code refused ok")

def broke(*a): raise stray.OutOfBudget()
ev = act(sorted(GOOD), broke); assert of(ev, "stopped") and not ev[-1]["complete"]; print("spending cap ok")
print("ALL PASSED")
