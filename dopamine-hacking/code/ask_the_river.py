"""Act 3: let it finish its thought, let it ask, and see whether dopamine steers better.

Written 25 Dec 2026, before any of these calls were made. Act 1 kept 1 of 6 tools. Its log showed why: every answer with a
program stopped at about 4,100 tokens, and the failures hit the 12,000-token limit or lost the connection after two minutes.

Twelve hidden rules: the six from Act 1, four harder ones, and two that are pure noise and can't be learned.

Question 1. Does more thinking help, and does asking help? Three copies of the same AI get the same 20 examples of the ten
rules that can be learned, and four tries at each:
  short   the Act 1 settings (12,000 tokens, the default thinking limit)
  think   up to 32,000 tokens of thinking
  ask     like think, but after a miss it picks the next five examples itself; the other two get five random ones
Main count: tools that get 1,000 of 1,000 fresh lists right within four tries, out of 40 per copy.
Decided beforehand: a gap of 8 or more out of 40 is worth talking about. Less than that is a tie.

Question 2. Does dopamine steer better? The asking copy gets up to eight tries at all twelve rules, whatever happens. A try depends
only on earlier tries at the same rule, so steer.py can replay these same tries under any way of choosing where to stray next.
Decided beforehand: 24 strays for 12 rules. Dopamine, unchanged since 23 Dec, against taking turns and against chasing surprise.
Dopamine wins if it brings home at least one tool more per river than taking turns. Less than that, either way, is a tie.

Question 3, added on 25 Dec 2026 at 16:57, while the first round was running and before anyone had read a score. Does it help to keep
several ideas alive? "Rethinking Abstraction in AI" (Ilievski et al., arXiv 2612.37879) argues that AI settles on one reading too early.
  hold    like ask, but it gives up to three different functions per try. The computer drops those that miss an example the AI has
          already seen, sends one survivor to the check, and asks for the lists on which the survivors disagree most.
Decided beforehand: hold against ask, within four tries, out of 40. A gap of 8 or more is worth talking about. Less is a tie.
Picking questions by disagreement is a known method (query by committee, Seung, Opper and Sompolinsky, 1992).

Question 4, added on 25 Dec 2026 at 17:37, while the other rounds were running. Only the first 27 tries had been read. Does it help to
stray further out? Verbalized Sampling (Zhang et al., arXiv 2510.01171) asks an AI for several answers with their probabilities.
  tail    starts from the first tries of ask. Before each stray it lists five mechanisms it would name with less than 10% probability
          each, then builds from the one that fits best. Everything else is the same as ask.
Main count: rules that ask did not solve on the first try and that come home within three strays, tail against ask.
Decided beforehand: a gap of 5 or more is worth talking about. Less is a tie.
Question 4 was not run: rounds 1 and 2 left almost nothing for it to improve.

Every number is reported, whatever it says. Four starts on twelve rules is still a small test.

  py ask_the_river.py              real: asks for the Lyber key, spends at most $60 in total
  py ask_the_river.py --resume     carries on with the newest run and adds whatever is missing
  py ask_the_river.py --round3     question 4, once the others are finished
"""
import getpass, http.client, json, math, random, re, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).parent
DEMO = Path.home()/"Desktop/Analogies-Whitepaper/ithaka-week/demo"
if not (HERE/"world.py").exists(): sys.path.insert(0, str(DEMO))
import jail, stray, world

URL = "https://api.lyber.ai/v1/chat/completions"
MODEL, PRICE_IN, PRICE_OUT = stray.MODELS["deepseek"]
CAP, SEEDS, TRIES, NEW, AT_ONCE = 60.00, (101, 102, 103, 104), 4, 5, 30
LONG = {"max_tokens": 40000, "reasoning_effort": "high", "thinking_token_budget": 32000}
ARMS = {"short": {"max_tokens": 12000}, "think": LONG, "ask": LONG, "hold": LONG, "tail": LONG}
DEPTHS, CHAINS = [1, 2, 4, 8, 16], 50

def tide(x): return [(x[(i + x[0]) % 6] + i*x[5]) % 10 for i in range(6)]
def spread(x):
    for _ in range(2): x = [(x[i-1] + x[i] + x[(i+1) % 6]) % 10 for i in range(6)]
    return x
def one_pass(x):
    y = list(x)
    for i in range(5):
        if y[i] > y[i+1]: y[i], y[i+1] = y[i+1], y[i]
    return y[::-1] if sum(x) % 2 else y
def count_out(x):
    left, out, at = list(x), [], 0
    while left: at = (at + x[0] + 1) % len(left); out.append(left.pop(at))
    return out
KNOWN = {op: f for op, (_, f) in world.HIDDEN.items()} | {"op_7": tide, "op_8": spread, "op_9": one_pass, "op_10": count_out}
NOISE = ["op_11", "op_12"]
RULES = [*KNOWN, *NOISE]
PLAN = {"short": (list(KNOWN), TRIES), "think": (list(KNOWN), TRIES), "ask": (RULES, 8), "hold": (RULES, 8), "tail": (list(KNOWN), TRIES)}
ROUNDS = ("short", "think", "ask", "hold")
ASK = """
After the code, add one last line starting "ASK:" with five lists you would most like to see the answer for, written like
ASK: [[0,0,0,0,0,0],[1,0,0,0,0,0],[0,1,0,0,0,0],[0,0,1,0,0,0],[0,0,0,1,0,0]]
Pick the five that would best settle what you are least sure about. If your function is wrong, you will get their answers."""

ONE = "the function in one ```python block"
THREE = ("up to three functions, each called tool and each in its own ```python block. They must come from really different ideas "
         "about the rule, so don't settle too early. Put the one you trust most first")
SPOTS = [[v]*6 for v in range(10)] + [[v if i == j else 0 for i in range(6)] for j in range(6) for v in (1, 5, 9)]

NEAR = "Find one real mechanism there that behaves like these examples, and build the function from how it works."
FAR = """List five real mechanisms from there, each with the probability that you would name it for these examples.
Please sample at random from the tails of the distribution, such that the probability of each is less than 0.10.
Then take the one that fits the examples best, and build the function from how it works.
Start your answer with five lines, one per mechanism, written like
MAYBE: 0.04 | the mechanism"""
assert NEAR in stray.STRAY

class Stop(Exception): "Nothing more should be sent."
class Failed(Exception): "This one call gave no answer."

class Purse:
    """Holds the worst case of every open call, so parallel calls can't pass the cap together."""
    def __init__(self, cap): self.cap, self.spent, self.held, self.lock = cap, 0.0, 0.0, threading.Lock()
    def worst(self, prompt, tokens): return ((len(prompt.encode()) + 200)*PRICE_IN + tokens*PRICE_OUT)/1e6
    def hold(self, dollars):
        with self.lock:
            if self.spent + self.held + dollars > self.cap: raise Stop("The next call could pass the spending cap.")
            self.held += dollars; return self.cap - self.spent
    def settle(self, held, dollars):
        with self.lock: self.held -= held; self.spent += dollars

class Lyber:
    def __init__(self, key, purse, url=URL, patience=1.0, gap=1.05):
        self.key, self.purse, self.url, self.patience, self.gap = key, purse, url, patience, gap
        self.lock, self.next, self.dead = threading.Lock(), 0.0, None
    def pace(self):
        with self.lock: now = time.monotonic(); at = max(now, self.next); self.next = at + self.gap   # under 60 a minute
        time.sleep(max(0, at - now))
    def ask(self, prompt, settings):
        """Streams one answer. Returns text, why it ended, tokens used, dropped calls."""
        worst, drops, busy = self.purse.worst(prompt, settings["max_tokens"]), 0, 0
        while True:
            if self.dead: raise Stop(self.dead)
            self.pace(); left = self.purse.hold(worst); cost = worst                     # an unclear charge counts at its worst
            body = {"model": MODEL, "messages": [{"role": "user", "content": prompt}], "stream": True,
                    "stream_options": {"include_usage": True}, "max_cost_micro_usdc": math.floor(left*1e6), **settings}
            req = urllib.request.Request(self.url, json.dumps(body).encode(), {"Authorization": "Bearer " + self.key,
                    "Content-Type": "application/json", "Accept": "text/event-stream", "User-Agent": "python-client/1.0"})
            text, end, use, done, begun = [], None, {}, False, time.monotonic()
            try:
                with urllib.request.urlopen(req, timeout=180, context=getattr(stray, "TRUST", None) if self.url.startswith("https") else None) as r:
                    for raw in r:
                        if time.monotonic() - begun > 1500: raise TimeoutError
                        line = raw.decode("utf-8", "replace").strip()
                        if not line.startswith("data:"): continue
                        if line[5:].strip() == "[DONE]": done = True; break
                        d = json.loads(line[5:])
                        if d.get("error"): raise ValueError("error in stream")
                        use = d.get("usage") or use
                        for c in (d.get("choices") or [])[:1]:
                            text.append((c.get("delta") or {}).get("content") or ""); end = c.get("finish_reason") or end
                if not (done or end): raise ConnectionError("the stream ended early")
                if "completion_tokens" in use: cost = (use.get("prompt_tokens", 0)*PRICE_IN + use["completion_tokens"]*PRICE_OUT)/1e6
                return "".join(text), end, use.get("completion_tokens"), drops
            except urllib.error.HTTPError as e:
                said = e.read().decode("utf-8", "replace")[:300].replace(self.key, "[key]")
                if e.code < 500: cost = 0.0
                if e.code == 429 and busy < 60: busy += 1; pause = 5 + random.random()*10
                elif e.code < 500: self.dead = "Your key has its own spending limit in Lyber, and it is used up. Raise it there first." if "key_spend_limit" in said else f"Lyber answered {e.code}: {said}"; raise Stop(self.dead)
                else: drops += 1; pause = 5
            except (OSError, ValueError, http.client.HTTPException): drops += 1; pause = 5
            finally: self.purse.settle(worst, cost)
            if drops >= 3: raise Failed("three calls in a row were dropped")
            time.sleep(pause*self.patience)

def wishes(reply):
    """The lists the AI asked to see. Anything that is not a list of six digits is ignored."""
    found = re.findall(r"ASK:\s*(\[.*\])", reply)
    try: asked = json.loads(found[-1]) if found else []
    except ValueError: asked = []
    good = [x for x in asked if type(x) is list and len(x) == 6 and all(type(v) is int and 0 <= v <= 9 for v in x)]
    return [list(x) for x in dict.fromkeys(map(tuple, good))][:NEW]

def answers(codes, lists):
    """What each piece of code gives for each list. Code the reader refuses gives nothing."""
    ok = {}
    for i, c in enumerate(codes):
        try: jail.read_strictly(c); ok[str(i)] = c
        except jail.Refused: pass
    got = jail.run(ok, [([n], x) for n in ok for x in lists]) if ok else []
    return [got[list(ok).index(str(i))*len(lists):][:len(lists)] if str(i) in ok else [None]*len(lists) for i in range(len(codes))]

def split(codes, rng):
    """The lists on which these ideas disagree most, and the share of lists on which they disagree at all."""
    lists = SPOTS + [world.random_list(rng) for _ in range(400)]; kinds = [len(set(map(str, a))) for a in zip(*answers(codes, lists))]
    order = sorted(range(len(lists)), key=lambda i: (-kinds[i], rng.random()))
    return [lists[i] for i in order if kinds[i] > 1][:NEW], round(sum(k > 1 for k in kinds)/len(kinds), 4)

def rebuild(e):
    """The parts of a recorded answer that matter, so a stopped rule can carry on where it was."""
    blocks = e.get("new") or ([e["code"]] if e["code"] else [])
    return (f"ANALOGY: {e['analogy']}\n" if e["analogy"] else "") + "".join(f"```python\n{c}\n```\n" for c in blocks) + (f"ASK: {json.dumps(e['wished'] if 'wished' in e else e['asked'])}" if e["asked"] or e.get("wished") else "")

def one_rule(model, log, arm, seed, op, door, past=()):
    """All tries at one rule, until it is solved or the tries run out. Tries in past were made before a stop and are not made again."""
    like = "ask" if arm == "tail" else arm                                          # tail is tested on the same fresh lists as ask
    name = f"{seed}-{op}"; rng, extra, luck = random.Random(name), random.Random(name + "-extra"), random.Random(f"{name}-{like}-noise")
    answer = KNOWN.get(op) or (lambda x: world.random_list(luck))                    # noise: a new random answer every time
    first = random.Random(name + "-first")                                          # noise examples are the same for every copy too
    base = stray.RULES + "\n" + stray.show([(x, answer(x) if op in KNOWN else world.random_list(first)) for x in (world.random_list(rng) for _ in range(20))])
    practice = [(x, answer(x)) for x in (world.random_list(rng) for _ in range(40))]
    fresh, more, failed = random.Random(f"{name}-{like}-check"), [], ""
    seen, ideas = [tuple(map(json.loads, l.split(" -> "))) for l in base.splitlines() if l.startswith("[") and " -> [" in l], []
    for attempt in range(PLAN[arm][1]):
        prompt = base + ("\n" + stray.show(more) if more else "") + failed + (stray.STRAY if attempt else stray.HOME) + (ASK if arm in ("ask", "hold", "tail") else "")
        if arm == "tail": prompt = prompt.replace(NEAR, FAR)
        if arm == "hold": prompt = prompt.replace(ONE, THREE)
        begun = time.time()
        old = past[attempt] if attempt < len(past) else None
        try: reply, end, tokens, drops = (rebuild(old), None, None, 0) if old else model.ask(prompt, ARMS[arm])
        except Failed as e: reply, end, tokens, drops = "", str(e), None, 3
        code, analogy = stray.parse(reply); right, note, score = 0, "no program", 0.0
        alive, apart, questions = [], None, []
        if arm == "hold":
            new = [b.strip() for b in re.findall(r"```(?:python|py)?\s*\n(.*?)```", reply, re.S)][:3]
            ideas = list(dict.fromkeys(ideas + new)); known = seen + more
            with door:
                fit = [sum(g == y for g, (_, y) in zip(a, known)) for a in answers(ideas, [x for x, _ in known])] if ideas else []
                alive = [c for c, n in zip(ideas, fit) if n == len(known)]
                if len(alive) > 1: questions, apart = split(alive, extra)
            fresh_alive = [c for c in new if c in alive]                      # the newest idea that survived; if none did, the best new one
            code = (fresh_alive or alive[::-1] or sorted(new, key=lambda c: -fit[ideas.index(c)]) or [None])[0]
        if code:
            tests = [(x, answer(x)) for x in world.check_inputs(fresh)]
            with door:
                try: got = jail.run({"t": code}, [(["t"], x) for x, _ in tests + practice]); note = None
                except jail.Refused as e: note = f"refused before running: {e}"
            if note is None:
                right = sum(g == y for g, (_, y) in zip(got, tests)); mine = list(zip(got[len(tests):], practice))
                score = sum(sum(p == q for p, q in zip(g, y)) for g, (_, y) in mine if g)/(6*len(practice))
                wrong = [(x, g, y) for g, (x, y) in mine if g != y][:4]
                if wrong: failed = f"\n\nLast attempt:\n```python\n{code}\n```\nIts mistakes:\n" + "\n".join(f"{x} -> gave {g}, should be {y}" for x, g, y in wrong)
        chosen = (questions + [w for w in wishes(reply) if w not in questions])[:NEW] if arm in ("ask", "hold", "tail") else []
        if old:
            if (right, round(score, 4)) != (old["right"], old["score"]): raise RuntimeError(f"try {attempt + 1} does not repeat: {right} instead of {old['right']}")
        else: log("try", arm=arm, seed=seed, op=op, attempt=attempt, right=right, score=round(score, 4), note=note, code=code, analogy=analogy if attempt else None,
            asked=chosen, **({"ideas": len(ideas), "alive": len(alive), "apart": apart, "by_split": len(questions), "new": new, "wished": wishes(reply)} if arm == "hold" else {"maybe": [[a, b.strip()[:160]] for a, b in re.findall(r"MAYBE:\s*([\d.]+)\s*\|\s*(.+)", reply)][:5]} if arm == "tail" else {}), end=end, tokens=tokens, drops=drops, seconds=round(time.time() - begun), spent=round(model.purse.spent, 4))
        if right == 1000: return
        lists = chosen + [world.random_list(extra) for _ in range(NEW - len(chosen))]
        more += [(x, answer(x)) for x in lists]

def begun_rules(events):
    out = {}
    for e in events:
        if e["what"] == "try": out.setdefault((e["arm"], e["seed"], e["op"]), []).append(e)
    return out

def chains(events):
    """The tries of every finished rule."""
    out = begun_rules(events)
    return {k: v for k, v in out.items() if v[-1]["right"] == 1000 or len(v) == PLAN[k[0]][1]}

def deeper(kept, drafts, seed):
    """Chains drawn from the ten rules that can be learned. A missing tool breaks the chain."""
    rng, broken, out = random.Random(f"{seed}-deeper"), "def tool(x):\n    return None", {}
    def usable(tools):
        ok = {}
        for op in KNOWN:
            try: jail.read_strictly(tools.get(op) or ""); ok[op] = tools[op]
            except jail.Refused: ok[op] = broken
        return ok
    def truth(c, x):
        for op in c: x = KNOWN[op](x)
        return x
    work = [(d, [rng.choice(list(KNOWN)) for _ in range(d)], world.random_list(rng)) for d in DEPTHS for _ in range(CHAINS)]
    for name, tools in (("kept", kept), ("drafts", drafts)):
        got = jail.run(usable(tools), [(c, x) for _, c, x in work])
        out[name] = {d: sum(g == truth(c, x) for g, (n, c, x) in zip(got, work) if n == d)/CHAINS for d in DEPTHS}
    return out

def summarise(events, seeds):
    done, out = chains(events), {}
    for a in ARMS:
        mine = {k: v for k, v in done.items() if k[0] == a and k[2] in KNOWN}
        kept = {k: next((e["code"] for e in v[:TRIES] if e["right"] == 1000), None) for k, v in mine.items()}
        full = [s for s in seeds if all((a, s, o) in mine for o in KNOWN)]
        deep = [deeper({o: kept[a, s, o] for o in KNOWN if kept[a, s, o]}, {o: mine[a, s, o][0]["code"] for o in KNOWN}, s) for s in full]
        out[a] = {"solved": sum(map(bool, kept.values())), "of": len(kept), "by_rule": {o: sum(bool(c) for k, c in kept.items() if k[2] == o) for o in KNOWN},
                  "depth": {n: {d: round(sum(c[n][d] for c in deep)/len(deep), 3) for d in DEPTHS} for n in ("kept", "drafts")} if deep else None}
    return out

def further(events):
    """Question 4: of the rules ask did not solve on the first try, how many came home within three strays?"""
    done = chains(events); open_ = [k for k, v in done.items() if k[0] == "ask" and k[2] in KNOWN and v[0]["right"] < 1000 and ("tail", *k[1:]) in done]
    return {"rules": len(open_), **{a: sum(any(e["right"] == 1000 for e in done[(a, *k[1:])][:TRIES]) for k in open_) for a in ("ask", "tail")}}

def play(model, path, seeds=SEEDS, at_once=AT_ONCE, say=print, arms=ROUNDS):
    lock, door, begun = threading.Lock(), threading.Semaphore(3), time.time()
    events = [json.loads(l) for l in path.read_text("utf-8").splitlines()] if path.exists() else []
    def log(what, **more):
        e = {"what": what, "at": round(time.time(), 2), **more}
        with lock:
            events.append(e)
            with path.open("a", encoding="utf-8") as f: f.write(json.dumps(e) + "\n")
    if "tail" in arms:                                                               # tail takes over the first tries of ask
        ask = {k: v for k, v in chains(events).items() if k[0] == "ask" and k[2] in KNOWN}; mine = begun_rules(events)
        if len(ask) < len(seeds)*len(KNOWN): say("The asking copy has not finished yet, so this round can't start."); return None
        for (_, s, o), v in ask.items():
            if ("tail", s, o) not in mine: log("try", **{**{k: x for k, x in v[0].items() if k not in ("what", "at")}, "arm": "tail", "copied": True})
    model.purse.spent = max([e.get("spent", 0) for e in events], default=0.0)
    ready, past = set(chains(events)), begun_rules(events); jobs = [(a, s, o) for s in seeds for o in RULES for a in arms if o in PLAN[a][0]]; todo = [j for j in jobs if j not in ready]
    log("resumed" if events else "start", model=MODEL, cap=model.purse.cap, seeds=list(seeds), rules=RULES, noise=NOISE, tries={a: PLAN[a][1] for a in ARMS}, new=NEW, arms=ARMS)
    try: hello = model.ask("Answer with the word yes.", {**LONG, "max_tokens": 3000, "thinking_token_budget": 1000})      # costs under a cent
    except (Stop, Failed) as e: log("stopped", why=str(e)); say(f"Stopped before the test began: {e}"); return None
    log("hello", end=hello[1], tokens=hello[2]); say(f"Lyber answers. Starting: {len(todo)} rules to go.")
    todo.sort(key=lambda j: (j[0] == "hold", j[2] not in NOISE, j[0] != "ask"))          # the first round before the second, the longest first
    stopped, count = [], [len(jobs) - len(todo)]
    def work(job):
        try: one_rule(model, log, *job, door, past.get(job, ()))
        except Stop as e: stopped.append(str(e)); return
        except Exception as e: log("broke", job=job, why=f"{type(e).__name__}: {e}"[:300]); stopped.append(f"{job}: {type(e).__name__}"); return
        with lock: count[0] += 1; home = {a: sum(v[-1]["right"] == 1000 for k, v in chains(events).items() if k[0] == a) for a in arms}
        say(f"{count[0]} of {len(jobs)} rules finished   tools home: " + ", ".join(f"{a} {n}" for a, n in home.items()) + f"   ${model.purse.spent:.2f}   {(time.time()-begun)/60:.0f} min")
    with ThreadPoolExecutor(at_once) as pool: list(pool.map(work, todo))
    finished = chains(events); missing = sum(j not in finished for j in jobs); out = {"complete": not missing, "missing": missing, "why": sorted(set(stopped)), "spent": round(model.purse.spent, 4), "arms": summarise(events, seeds), "further": further(events)}
    log("done" if not missing else "stopped", **out); return out

def main():
    key = "".join(c for c in getpass.getpass("Paste the Lyber key (you will not see it), then press Enter: ") if c.isprintable()).strip()
    if not key.startswith("lyber_"): sys.exit("That does not look like a Lyber key, so nothing was sent.")
    if input(f"This spends at most ${CAP:.2f} of Lyber credit in total, what this run has already used included. Type yes: ").strip().lower() != "yes": sys.exit("Nothing sent.")
    (HERE/"runs").mkdir(exist_ok=True); path = HERE/"runs"/f"{time.strftime('%Y%m%d-%H%M%S')}-ask-the-river.jsonl"
    if "--resume" in sys.argv or "--round3" in sys.argv: path = max((HERE/"runs").glob("*-ask-the-river.jsonl"), default=path)
    print("\nAct 3. This can take one to two hours. Leave this window open.\n", flush=True)
    s = play(Lyber(key, Purse(CAP)), path, say=lambda t: print(t, flush=True), arms=("tail",) if "--round3" in sys.argv else ROUNDS)
    if s:
        print("\n" + "\n".join(f"{a}: {v['solved']} of {v['of']} rules solved within {TRIES} tries" for a, v in s["arms"].items() if v["of"]) + f"\nAbout ${s['spent']:.2f} spent.")
        if not s["complete"]: print(f"{s['missing']} rules are unfinished: {'; '.join(s['why'])}\nTo carry on, run the same command with --resume at the end.")
    print("Saved", path, "\nDone. Tell Claude it finished.")

if __name__ == "__main__": main()
