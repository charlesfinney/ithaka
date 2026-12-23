"""The Ithaka demo: try at home, stray for an analogy, keep only checked tools, then go deeper.

A demonstration, not the experiment. It compares nothing fairly and proves nothing.

  python stray.py                      rehearsal: made-up answers, no internet, no cost
  python stray.py --live --cap 2       real model, spends Lyber credit, at most $2
  python stray.py --replay runs/X.jsonl
Then open http://127.0.0.1:8777
"""
import argparse, json, math, os, random, re, sys, threading, time, urllib.error, urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import jail, world
from dopamine import Dopamine, Turns

HERE = Path(__file__).parent
HARD_CAP = 5.00          # dollars; --cap can't go above this
MAX_TOKENS = 12000
MODELS = {               # dollars per million tokens in / out, Lyber pricing page, 22 Dec 2026
    "deepseek": ("deepseek-v4.1-flash-1214-abliterated", 0.30, 1.20),
    "qwen": ("qwen4-35b-a3b-abliterated", 0.04, 0.15),
    "kimi": ("kimi-k31-pro-abliterated", 4.00, 15.00),
}
DEPTHS = [1, 2, 4, 8, 16]

RULES = """A hidden rule turns a list of 6 digits (0 to 9) into another list of 6 digits. Work out the rule from the examples.

Write a Python function tool(x) that takes the list and returns the new list of 6 ints.
Use plain Python only: no imports, no try, no classes, no f-strings, no names starting with an underscore.
It must be right on every possible list, not only these examples.
"""
HOME = "\nAnswer with the function in one ```python block."
STRAY = """
Earlier attempts failed the check. Stop refining them. Go somewhere distant: physics, biology, machines, games, music, anything.
Find one real mechanism there that behaves like these examples, and build the function from how it works.
Answer with one line starting "ANALOGY:" that names the mechanism in under 15 words, then the function in one ```python block."""

class OutOfBudget(Exception): pass
class CallFailed(Exception): pass

class Purse:
    """Counts every call. An unclear charge is counted at its worst case."""
    def __init__(self, cap, price_in, price_out):
        self.cap, self.pi, self.po, self.spent = cap, price_in/1e6, price_out/1e6, 0.0
    def worst(self, prompt):
        return (len(prompt.encode()) + 200)*self.pi + MAX_TOKENS*self.po     # a token is at least one byte
    def allow(self, prompt):
        if self.spent + self.worst(prompt) > self.cap: raise OutOfBudget()
    def charge(self, dollars): self.spent += dollars

class Lyber:
    def __init__(self, model, purse):
        self.model, self.purse = model, purse
        self.key = os.environ.get("LYBER_API_KEY", "")
        if not self.key: sys.exit("LYBER_API_KEY is not set, so nothing was sent.")
    def ask(self, prompt, op, attempt):
        for wait in (3, 10, None):
            self.purse.allow(prompt)
            left = self.purse.cap - self.purse.spent
            body = {"model": self.model, "messages": [{"role": "user", "content": prompt}], "max_tokens": MAX_TOKENS,
                    "max_cost_micro_usdc": math.floor(left*1e6)}
            req = urllib.request.Request("https://api.lyber.ai/v1/chat/completions", json.dumps(body).encode(),
                    {"Authorization": "Bearer " + self.key, "Content-Type": "application/json", "User-Agent": "python-client/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=600) as r: data = json.load(r)
            except urllib.error.HTTPError as e:
                text = e.read().decode("utf-8", "replace")[:300].replace(self.key, "[key]")
                if e.code >= 500: self.purse.charge(self.purse.worst(prompt))
                if wait and (e.code == 429 or e.code >= 500): time.sleep(wait); continue
                raise CallFailed(f"Lyber answered {e.code}: {text}")
            except (OSError, ValueError) as e:                                 # includes timeouts: may have been charged
                self.purse.charge(self.purse.worst(prompt))
                if wait: time.sleep(wait); continue
                raise CallFailed(f"no usable answer: {type(e).__name__}")
            use = data.get("usage") or {}
            if "prompt_tokens" in use and "completion_tokens" in use:
                self.purse.charge(use["prompt_tokens"]*self.purse.pi + use["completion_tokens"]*self.purse.po)
            else: self.purse.charge(self.purse.worst(prompt))
            choice = (data.get("choices") or [{}])[0]
            return (choice.get("message") or {}).get("content") or ""

class Rehearsal:
    """Stands in for a model. Its answers were written by hand to exercise every path."""
    def __init__(self, pause): self.pause = pause
    def ask(self, prompt, op, attempt):
        import rehearsal
        time.sleep(self.pause)
        answers = rehearsal.ANSWERS[op]
        return answers[min(attempt, len(answers)-1)]

def parse(reply):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", reply, re.S)
    found = re.search(r"ANALOGY:\s*(.+)", reply)
    return (blocks[-1].strip() if blocks else None), (found.group(1).strip(" *")[:160] if found else None)

def show(pairs): return "\n".join(f"{x} -> {y}" for x, y in pairs)

def check(code, op, inputs):
    """How many of the inputs the tool gets exactly right."""
    try: got = jail.run({op: code}, [([op], x) for x in inputs])
    except jail.Refused as e: return 0, f"refused before running: {e}"
    right = sum(g == world.apply_chain([op], x) for g, x in zip(got, inputs))
    return right, None

def practice_score(got, op, practice):
    """Share of digits right on practice lists. Steers the straying; it never decides what is kept."""
    good = sum(sum(p == q for p, q in zip(g, world.apply_chain([op], x))) for g, x in zip(got, practice) if g)
    return good/(6*len(practice))

def play(model, purse, log, seed, strays, use_dopamine=True):
    rng = random.Random(seed)
    names = list(world.HIDDEN)
    guide = Dopamine(names) if use_dopamine else Turns(names, strays)
    library, first, failed = {}, {}, {}
    setup = {op: (RULES + "\n" + show(world.examples(op, rng)), [x for x, _ in world.examples(op, rng, 40)]) for op in names}

    def attempt_one(op, attempt):
        """One try. Returns why the run must stop, or None."""
        base, practice = setup[op]
        kind = "stray" if attempt else "home"
        log("try", op=op, kind=kind, attempt=attempt, spent=purse.spent)
        try: reply = model.ask(base + failed.get(op, "") + (STRAY if attempt else HOME), op, attempt)
        except OutOfBudget: return "The next call could pass the spending cap, so the run stopped."
        except CallFailed as e: return str(e)
        code, analogy = parse(reply)
        if attempt == 0: first[op] = code or ""
        score = 0.0
        if code is None: right, note = 0, "no function in the answer"
        else: right, note = check(code, op, world.check_inputs(rng))          # fresh lists every time
        log("checked", op=op, kind=kind, attempt=attempt, analogy=analogy if attempt else None, code=code, right=right,
            note=note, spent=purse.spent)
        if code and note is None:           # mistakes and score come from practice lists, never from the check
            got = jail.run({op: code}, [([op], x) for x in practice])
            score = practice_score(got, op, practice)
            wrong = [(x, g, world.apply_chain([op], x)) for x, g in zip(practice, got) if g != world.apply_chain([op], x)][:4]
            failed[op] = f"\n\nLast attempt:\n```python\n{code}\n```\nIts mistakes:\n" + "\n".join(
                f"{x} -> gave {g}, should be {y}" for x, g, y in wrong)
        if attempt == 0: guide.home(op, score)
        else:
            progress, signal = guide.feel(op, score)
            if use_dopamine: log("dopamine", op=op, progress=round(progress, 4), signal=round(signal, 4), want=round(guide.want[op], 4))
        if right == 1000: library[op] = code; log("home", op=op, kind=kind, attempt=attempt)
        elif attempt == 0: log("waiting", op=op, want=round(guide.want[op], 4))
        return None

    stopped = None
    for op in names:
        stopped = attempt_one(op, 0)
        if stopped: break
    pool = strays*len(names)                # the same number of strays with or without dopamine
    while not stopped and pool:
        op = guide.choose([o for o in names if o not in library])
        if op is None: break
        pool -= 1; stopped = attempt_one(op, guide.tries[op] + 1)
    if stopped: log("stopped", why=stopped)
    else:
        for op in names:
            if op not in library: log("dropped", op=op)
    held = sorted(library)
    if held:
        log("deeper", tools=len(held), of=len(world.HIDDEN))
        for depth in DEPTHS:
            work = []
            for _ in range(200):
                x = world.random_list(rng); chain = [rng.choice(held) for _ in range(depth)]
                work.append((chain, x, world.apply_chain(chain, x)))
            score = {}
            for name, tools in (("checked", library), ("drafts", {o: first[o] for o in held})):
                usable = {}
                for o, code in tools.items():
                    try: jail.read_strictly(code); usable[o] = code
                    except jail.Refused: usable[o] = "def tool(x):\n    return None"
                got = jail.run(usable, [(c, x) for c, x, _ in work])
                score[name] = sum(g == y for g, (_, _, y) in zip(got, work))/len(work)
            log("depth", depth=depth, **score)
    log("done", tools=len(held), of=len(world.HIDDEN), spent=purse.spent, complete=stopped is None)

def serve(events, port):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/": kind, body = "text/html; charset=utf-8", (HERE/"page.html").read_bytes()
            elif self.path == "/events": kind, body = "application/json", json.dumps(list(events)).encode()
            else: self.send_error(404); return
            self.send_response(200)
            for k, v in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store")): self.send_header(k, v)
            self.end_headers(); self.wfile.write(body)
        def log_message(self, *a): pass
    server = ThreadingHTTPServer(("127.0.0.1", port), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true"); p.add_argument("--model", choices=MODELS, default="deepseek")
    p.add_argument("--cap", type=float, default=2.0); p.add_argument("--strays", type=int, default=3)
    p.add_argument("--seed", type=int, default=2026); p.add_argument("--pause", type=float, default=1.5)
    p.add_argument("--port", type=int, default=8777); p.add_argument("--replay"); p.add_argument("--exit", action="store_true")
    p.add_argument("--no-dopamine", action="store_true", help="give every rule the same number of strays")
    a = p.parse_args()
    if not 0 < a.cap <= HARD_CAP: sys.exit(f"The cap must be above 0 and at most ${HARD_CAP:.2f}.")
    events = []
    if a.replay:
        saved = [json.loads(line) for line in Path(a.replay).read_text("utf-8").splitlines()]
        serve(events, a.port); print(f"Replay at http://127.0.0.1:{a.port}")
        for e in saved: events.append({**e, "replay": True}); time.sleep(a.pause)
    else:
        name, pi, po = MODELS[a.model]
        purse = Purse(a.cap, pi, po)
        model = Lyber(name, purse) if a.live else Rehearsal(a.pause)
        if a.live and not a.exit and input(f"This spends up to ${a.cap:.2f} of Lyber credit on {name}. Type yes: ").strip() != "yes": sys.exit("Nothing sent.")
        (HERE/"runs").mkdir(exist_ok=True)
        path = HERE/"runs"/f"{datetime.now():%Y%m%d-%H%M%S}-{'live-' + a.model if a.live else 'rehearsal'}{'-no-dopamine' if a.no_dopamine else ''}.jsonl"
        def log(what, **more):
            e = {"what": what, "at": round(time.time(), 2), **more}; events.append(e)
            with path.open("a", encoding="utf-8") as f: f.write(json.dumps(e) + "\n")
            print(what, {k: v for k, v in more.items() if k != "code"}, flush=True)
        if not a.exit: serve(events, a.port); print(f"Open http://127.0.0.1:{a.port}")
        log("start", live=a.live, model=name if a.live else "none", cap=a.cap if a.live else 0, seed=a.seed, dopamine=not a.no_dopamine)
        play(model, purse, log, a.seed, a.strays, not a.no_dopamine)
        print("Saved", path)
    if not a.exit:
        print("The page stays up. Press Ctrl+C to stop.")
        try:
            while True: time.sleep(1)
        except KeyboardInterrupt: pass

if __name__ == "__main__": main()
