"""Free checks for ask_the_river.py: a pretend Lyber on this PC, no internet, no key, no credit. Run: python test_ask.py"""
import json, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import ask_the_river as river
import rehearsal, stray, world

bad = "def tool(x):\n    return list(x)"
GOOD = {op: stray.parse(rehearsal.ANSWERS[op][-1])[0] for op in world.HIDDEN} | {
    "op_7": "def tool(x):\n    return [(x[(i + x[0]) % 6] + i*x[5]) % 10 for i in range(6)]",
    "op_8": "def tool(x):\n    for k in range(2):\n        x = [(x[i-1] + x[i] + x[(i+1) % 6]) % 10 for i in range(6)]\n    return x",
    "op_9": "def tool(x):\n    y = list(x)\n    for i in range(5):\n        if y[i] > y[i+1]:\n            y[i], y[i+1] = y[i+1], y[i]\n    return y[::-1] if sum(x) % 2 else y",
    "op_10": "def tool(x):\n    left, out, at = list(x), [], 0\n    while left:\n        at = (at + x[0] + 1) % len(left)\n        out.append(left.pop(at))\n    return out"}
seen, lock, now, most = [], threading.Lock(), [0], [0]
class Pretend(BaseHTTPRequestHandler):
    mode = "normal"
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); prompt = body["messages"][0]["content"]
        with lock: seen.append(body); n = len(seen); now[0] += 1; most[0] = max(most[0], now[0])
        try:
            if self.mode == "nokey": return self.plain(401, '{"error": "bad key lyber_secret"}')
            if self.mode == "drop": self.sse([("half", None)], finish=False); return
            if n % 11 == 0: return self.plain(429, "busy")
            if n % 17 == 0: return self.plain(502, "gateway")
            if n % 23 == 0: self.sse([("half an ans", None)], finish=False); return
            if "ANALOGY" not in prompt and "function tool" in prompt and body["max_tokens"] == 12000: return self.sse([("", "length")])   # cut off while thinking
            asks = "ASK:" in prompt; op = next((o for o in river.KNOWN if self.fits(o, prompt)), None)
            code = GOOD[op] if op and asks and "ANALOGY" in prompt else bad
            if "really different ideas" in prompt:
                three = [bad, code, "def tool(x):\n    return list(x)[::-1]"]; return self.sse([("ANALOGY: three rivers\n" + "".join(f"```python\n{c}\n```\n" for c in three) + "ASK: [[0,0,0,0,0,0],[1,2,3,4,5,6],[1,2,3,4,5,6],[1,2,3,4,5,66],7]\n", "stop")])
            far = "MAYBE: 0.04 | a tide\nMAYBE: .09 | a loom\n" if "tails of the distribution" in prompt else ""
            self.sse([(far + "ANALOGY: a pretend river\n```python\n", None), (code + "\n```\n", None), ("ASK: [[0,0,0,0,0,0],[1,2,3,4,5,6],[1,2,3,4,5,6],[1,2,3,4,5,66],7]\n" if asks else "", "stop")])
        finally:
            with lock: now[0] -= 1
    def fits(self, op, prompt):
        pairs = [l.split(" -> ") for l in prompt.splitlines() if l.startswith("[") and " -> [" in l][:20]
        return all(river.KNOWN[op](json.loads(x)) == json.loads(y) for x, y in pairs)
    def plain(self, code, text): self.send_response(code); self.send_header("Content-Length", str(len(text))); self.end_headers(); self.wfile.write(text.encode())
    def sse(self, parts, finish=True):
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers(); put = lambda d: self.wfile.write(f"data: {d}\n\n".encode())
        self.wfile.write(b": keep-alive\n\n"); put(json.dumps({"choices": [{"delta": {"reasoning_content": "hmm"}, "finish_reason": None}]}))
        for text, end in parts: put(json.dumps({"choices": [{"delta": {"content": text}, "finish_reason": end}]}))
        if finish: put(json.dumps({"choices": [], "usage": {"prompt_tokens": 1000, "completion_tokens": 2000}})); put("[DONE]")
    def log_message(self, *a): pass

server = ThreadingHTTPServer(("127.0.0.1", 0), Pretend); threading.Thread(target=server.serve_forever, daemon=True).start()
def client(cap=9.0): return river.Lyber("lyber_secret", river.Purse(cap), f"http://127.0.0.1:{server.server_port}", patience=0, gap=0)
def run(cap=9.0, seeds=(1,)):
    seen.clear(); path = Path(tempfile.mkdtemp())/"run.jsonl"; m = client(cap); out = river.play(m, path, seeds, 8, say=lambda t: None)
    return m, out, [json.loads(l) for l in path.read_text("utf-8").splitlines()], path.read_text("utf-8")

import random
r = random.Random(5)
assert all(len(y) == 6 and all(type(v) is int and 0 <= v <= 9 for v in y) for f in river.KNOWN.values() for y in (f(world.random_list(r)) for _ in range(500))); print("every rule gives a valid list ok")
m, s, log, text = run(); tries = [e for e in log if e["what"] == "try"]
assert s["complete"] and s["missing"] == 0, s
assert s["arms"]["ask"]["by_rule"] == s["arms"]["hold"]["by_rule"] == {o: int(o != "op_6") for o in river.KNOWN} and s["arms"]["short"]["solved"] == s["arms"]["think"]["solved"] == 0, s["arms"]      # the stand-in for op_6 is wrong on purpose
d = s["arms"]["ask"]["depth"]["kept"]; assert d[1] > 0.7 and d[16] < 0.5 and s["arms"]["think"]["depth"]["kept"][1] == 0.0; print("full run ok")
cut = [e for e in tries if e["arm"] == "short" and e["attempt"] == 0]; assert len(cut) == 10 and all(e["end"] == "length" and e["note"] == "no program" for e in cut); print("cut-off thinking is recorded ok")
assert all(e["asked"] == [[0]*6, [1, 2, 3, 4, 5, 6]] for e in tries if e["arm"] == "ask") and not any(e["asked"] for e in tries if e["arm"] in ("short", "think")); print("only one copy asks, bad wishes ignored ok")
noisy = [e for e in tries if e["op"] in river.NOISE]; assert len(noisy) == 32 and not any(e.get("alive") for e in noisy) and all(e["right"] == 0 and e["score"] < 0.3 for e in noisy); print("noise can't be learned ok")
text_of = lambda b: b["messages"][0]["content"]
def lists(b): return [l for l in text_of(b).split("Last attempt")[0].splitlines() if l.startswith("[") and " -> [" in l]
rules = [b for b in seen if "function tool" in text_of(b)]
assert {len(lists(b)) for b in rules} == {20 + 5*k for k in range(8)}; print("five new examples per try ok")
firsts = {}
for b in rules:
    if "ANALOGY" not in text_of(b): firsts.setdefault(tuple(lists(b)), set()).add((b["max_tokens"], "ASK:" in text_of(b), "really different ideas" in text_of(b)))
assert sorted(map(len, firsts.values())) == [2, 2] + [4]*10; print("all four copies start from the same examples ok")
assert abs(m.purse.held) < 1e-9 and m.purse.spent > 0 and "lyber_secret" not in text; print("money adds up and the key is never saved ok")
near, exact = GOOD["op_6"], "def tool(x):\n    k = sum(x) % 6\n    y = list(x[k:]) + list(x[:k])\n    if x[0] == x[5]:\n        y[0] = 9 - y[0]\n    return y"
want, apart = river.split([near, exact], random.Random(1)); assert len(want) == 5 and all(x[0] == x[5] for x in want) and 0 < apart < 0.3; print("two close ideas: it asks exactly where they differ ok")
assert river.answers(["import os", bad], [[1, 2, 3, 4, 5, 6]]) == [[None], [[1, 2, 3, 4, 5, 6]]]; print("unsafe ideas are refused ok")
import steer
p = steer.paths(log); assert len(p) == 12 and all(len(v[1]) == 8 for o, v in p.items() if o in river.NOISE); c = steer.compare(p, rivers=50); assert c["take turns"]["home"] == 9.0, c
up = {f"op_{i}": [.3, .5, .7, 1.0] for i in range(1, 5)} | {f"op_{i}": [.3]*8 for i in range(5, 11)} | {o: [.1]*8 for o in river.NOISE}
assert steer.steer(steer.Dopamine, up, 14)[0] >= steer.steer(steer.WAYS["take turns"], up, 14)[0] and steer.steer(steer.Dopamine, up, 99)[2] < steer.steer(steer.WAYS["take turns"], up, 99)[2]; print("replay ok")
m, s, log, _ = run(cap=0.60); assert m.purse.spent <= 0.60 and not s["complete"] and s["missing"] > 0 and log[-1]["what"] == "stopped"; print("spending cap ok")
path = Path(tempfile.mkdtemp())/"again.jsonl"; path.write_text("".join(json.dumps(e) + "\n" for e in log), "utf-8"); had = len(river.chains(log)); seen.clear()
m = client(); s = river.play(m, path, (1,), 8, say=lambda t: None); again = [json.loads(l) for l in path.read_text("utf-8").splitlines()]; firsts = [(e["arm"], e["op"]) for e in again if e["what"] == "try" and e["attempt"] == 0]
part = [k for k, v in river.begun_rules(log).items() if k not in river.chains(log)]
assert s["complete"] and m.purse.spent > log[-1]["spent"] and len(firsts) == len(set(firsts)) == 44 and part and not any(e["what"] == "broke" for e in again); print(f"no rule gets a second first try ok ({len(part)} were stopped halfway)"); print(f"carrying on after a stop ok ({had} finished rules were kept)")
early = Path(tempfile.mkdtemp())/"early.jsonl"; early.write_text("".join(json.dumps(e) + "\n" for e in log if (e.get("arm"), e.get("op")) != ("ask", "op_3")), "utf-8"); assert river.play(client(), early, (1,), 8, say=lambda t: None, arms=("tail",)) is None; print("round 3 waits for the asking copy ok")
before = [json.loads(l) for l in path.read_text("utf-8").splitlines()]; seen.clear(); s = river.play(client(), path, (1,), 8, say=lambda t: None, arms=("tail",)); after = [json.loads(l) for l in path.read_text("utf-8").splitlines()][len(before):]
old = {e["op"]: e for e in before if e["what"] == "try" and e["arm"] == "ask" and e["attempt"] == 0 and e["op"] in river.KNOWN}; copied = [e for e in after if e.get("copied")]
assert s["complete"] and len(copied) == 10 and all(old[e["op"]]["code"] == e["code"] and old[e["op"]]["asked"] == e["asked"] for e in copied)
assert not any(text_of(b).startswith("A hidden rule") and "ANALOGY" not in text_of(b) for b in seen) and all(river.NEAR not in text_of(b) for b in seen); new = [e for e in after if e["what"] == "try" and not e.get("copied")]
assert new and all(e["maybe"] == [["0.04", "a tide"], [".09", "a loom"]] for e in new) and not any(e["what"] == "broke" for e in after) and s["further"] == {"rules": 10, "ask": 9, "tail": 9}, s["further"]; print("round 3 starts from the same first tries and only strays differently ok")
Pretend.mode = "nokey"; m, s, log, text = run(); assert s is None and len(seen) == 1 and "secret" not in text and m.purse.spent == 0; print("a wrong key stops at once ok")
Pretend.mode = "drop"; m, s, log, _ = run(); assert s is None and len(seen) == 3; print("a dead line stops at once ok")
w = river.Purse(1).worst; worst = lambda a: sum(PLAN_TRIES for PLAN_TRIES in [river.PLAN[a][1]]*len(river.PLAN[a][0]))*4*w("x"*4500, river.ARMS[a]["max_tokens"])
print("worst case if no call is dropped: $%.2f, cap $%.2f" % (sum(map(worst, river.ARMS)), river.CAP)); assert sum(map(worst, river.ARMS)) < river.CAP
print("most calls at once:", most[0]); print("ALL PASSED")
