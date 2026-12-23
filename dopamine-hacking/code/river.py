"""Act 2: the river turns. When should an AI stop trusting a tool that used to work?

Takes the checked tools from a finished Act 1 run and uses them for 100 days, in three copies of the AI:
  never    never forgets: a tool that passed once is trusted for good
  unused   forgets any tool it has not used for 30 days
  trust    forgets a tool when it keeps doing worse than expected; keeps the old one on a shelf

On day 31 some hidden rules turn round (their answers now read right to left). On day 61 one turns back.
On day 15 one healthy tool has a bad day: right answers are marked wrong. A good forgetter should shrug that off.
One tool is needed on days 1-5 and then not again until day 80.
All settings were fixed on 23 Dec 2026 before the first real run. The first two copies can't notice a turned rule,
by design, so this shows how the mechanism works; it is not a fair contest. A copy that rechecks every tool on a
schedule is not included and could do as well.

  python river.py RUN.jsonl              rehearsal, free
  python river.py RUN.jsonl --live       real model, at most $0.50 (needs LYBER_API_KEY)
"""
import argparse, json, random, sys, time
from pathlib import Path
HERE = Path(__file__).parent
DEMO = HERE
sys.path.insert(0, str(DEMO))
import jail, stray, world
from dopamine import RATE

DAYS, TURN, BACK, BAD, RARE_UNTIL, RARE_FROM = 100, 31, 61, 15, 5, 80
UNUSED, DOUBT, LISTS, TRIES, CAP = 30, 0.40, 10, 4, 0.50
AGENTS = ["never", "unused", "trust"]

class Rehearsal:
    """Hand-written stand-in answers: first a wrong one, then a right one."""
    def ask(self, prompt, op, attempt, old):
        import rehearsal
        if old is None: return rehearsal.ANSWERS[op][-1]
        if attempt == 0: return rehearsal.reply(old)
        body = old.replace("def tool(", "def before(", 1)
        return rehearsal.reply(body + "\n\ndef tool(x):\n    return list(before(x))[::-1]", "a tidal river: the same water, running the other way")

def library(events):
    """The checked tools of a finished run."""
    code, held = {}, {}
    for e in events:
        if e["what"] == "checked": code[e["op"]] = e["code"]
        elif e["what"] == "home": held[e["op"]] = code[e["op"]]
    return held

def plan(ops, rng):
    """Which tools turn, which one turns back, which is rarely needed, which has the bad day."""
    ops = list(ops); rng.shuffle(ops)
    rare = ops.pop() if len(ops) > 1 else None
    turned = ops[:2] if len(ops) > 2 else ops[:1]
    calm = [o for o in ops if o not in turned]
    return {"rare": rare, "turned": turned, "back": turned[0], "bad": calm[0] if calm else None}

def main():
    p = argparse.ArgumentParser(); p.add_argument("run"); p.add_argument("--live", action="store_true"); a = p.parse_args()
    first = [json.loads(l) for l in Path(a.run).read_text("utf-8").splitlines() if l.strip()]
    if first[-1]["what"] != "done": sys.exit("That Act 1 run did not finish.")
    if a.live and not first[0]["live"]: sys.exit("A real Act 2 needs a real Act 1 run.")
    tools = library(first)
    if not tools: sys.exit("No tool came home in Act 1, so there is nothing to forget.")
    seed = first[0]["seed"]; P = plan(tools, random.Random(seed + 1))
    if a.live:
        name = first[0]["model"]; price = next(m for m in stray.MODELS.values() if m[0] == name)
        purse = stray.Purse(CAP, price[1], price[2]); lyber = stray.Lyber(name, purse)
        ask = lambda prompt, op, attempt, old: lyber.ask(prompt, op, attempt)
    else: name, purse, ask = "none", stray.Purse(CAP, 0, 0), Rehearsal().ask

    def turned(op, day): return op in P["turned"] and day >= TURN and not (op == P["back"] and day >= BACK)
    def truth(op, day, x):
        y = world.apply_chain([op], x)
        return y[::-1] if turned(op, day) else y
    def needed(op, day): return op != P["rare"] or day <= RARE_UNTIL or day >= RARE_FROM

    rng = random.Random(seed + 2)                                   # the same tasks for all three copies
    tasks = {(op, d): [world.random_list(rng) for _ in range(LISTS)] for op in tools for d in range(1, DAYS+1)}
    cache = {}
    def answers(op, code, day):
        if (op, code) not in cache:
            flat = [x for d in range(1, DAYS+1) for x in tasks[op, d]]
            cache[op, code] = jail.run({op: code}, [([op], x) for x in flat])
        return cache[op, code][(day-1)*LISTS:day*LISTS]

    out = HERE/"runs"; out.mkdir(exist_ok=True)
    path = out/f"{time.strftime('%Y%m%d-%H%M%S')}-river-{'live' if a.live else 'rehearsal'}.jsonl"
    def log(what, **more):
        e = {"what": what, **more}
        with path.open("a", encoding="utf-8") as f: f.write(json.dumps(e) + "\n")
        if what != "day": print(what, {k: v for k, v in more.items() if k != "code"}, flush=True)
    log("start", live=a.live, model=name, cap=CAP, seed=seed, source=Path(a.run).name, dopamine=first[0]["dopamine"], tools=sorted(tools),
        days=DAYS, turn=TURN, back_day=BACK, bad_day=BAD, rare_from=RARE_FROM, unused=UNUSED, doubt=DOUBT, lists=LISTS, plan=P)

    calls = {g: 0 for g in AGENTS}; stopped = []
    def passes(op, code, day, r):
        """Right on 1,000 of 1,000 fresh lists under today's rule?"""
        xs = world.check_inputs(r)
        try: got = jail.run({op: code}, [([op], x) for x in xs])
        except jail.Refused: return 0
        return sum(g == truth(op, day, x) for g, x in zip(got, xs))
    def relearn(agent, op, day, old, r):
        """Up to four tries at a new tool: one at home, then three strays. Same rules as Act 1."""
        ex = lambda n: [(x, truth(op, day, x)) for x in (world.random_list(r) for _ in range(n))]
        base = stray.RULES + (f"\nThis tool used to be right, but the hidden rule has changed:\n```python\n{old}\n```\nExamples of the rule now:\n" if old else "\n") + stray.show(ex(20))
        practice, failed = ex(40), ""
        for attempt in range(TRIES):
            try: reply = ask(base + failed + (stray.STRAY if attempt else stray.HOME), op, attempt, old)
            except stray.OutOfBudget: stopped.append("spending cap reached"); return None
            except stray.CallFailed as e: stopped.append(str(e)); return None
            calls[agent] += 1; code, analogy = stray.parse(reply); right = 0
            if code:
                try: jail.read_strictly(code)
                except jail.Refused: pass
                else:
                    right = passes(op, code, day, r)
                    got = jail.run({op: code}, [([op], x) for x, _ in practice])
                    failed = f"\n\nLast attempt:\n```python\n{code}\n```\nIts mistakes:\n" + "\n".join(
                        f"{x} -> gave {g}, should be {y}" for (x, y), g in zip(practice, got) if g != y)[:1200]
            log("try", agent=agent, op=op, day=day, attempt=attempt, analogy=analogy if attempt else None, right=right, code=code, spent=purse.spent)
            if right == 1000: return code
        return None

    for agent in AGENTS:
        r = random.Random(f"{seed}-{agent}")
        now, last, shelf = dict(tools), {o: 1 for o in tools}, {o: [] for o in tools}
        trust, asked = {o: 1.0 for o in tools}, set()
        for day in range(1, DAYS+1):
            if stopped: break
            for op in sorted(tools):
                if agent == "unused" and now[op] and day - last[op] > UNUSED:
                    now[op] = None; log("forgot", agent=agent, op=op, day=day, why="unused")
                if not needed(op, day): continue
                last[op] = day
                if agent == "trust" and not now[op]:                # an old tool may be right again: checking costs no model call
                    now[op] = next((c for c in shelf[op] if passes(op, c, day, r) == 1000), None)
                    if now[op]: trust[op] = 1.0; log("returned", agent=agent, op=op, day=day)
                if not now[op]:
                    log("day", agent=agent, op=op, day=day, right=0, wrong=0, unsure=LISTS, trust=round(trust[op], 3))
                    if agent == "unused" and op not in asked:
                        asked.add(op); now[op] = relearn(agent, op, day, None, r)
                        log("relearned" if now[op] else "gave_up", agent=agent, op=op, day=day)
                    continue
                good = sum(g == truth(op, day, x) for g, x in zip(answers(op, now[op], day), tasks[op, day]))
                felt = 0 if (op == P["bad"] and day == BAD) else good/LISTS       # the bad day: the report is wrong, not the tool
                if agent == "trust": trust[op] += RATE*(felt - trust[op])         # the same dopamine update as Act 1
                log("day", agent=agent, op=op, day=day, right=good, wrong=LISTS-good, unsure=0, trust=round(trust[op], 3))
                if agent == "trust" and trust[op] < DOUBT:
                    old = now[op]; now[op] = None
                    log("forgot", agent=agent, op=op, day=day, why="kept failing")
                    back = next((c for c in shelf[op] if c != old and passes(op, c, day, r) == 1000), None)
                    if old not in shelf[op]: shelf[op].append(old)
                    now[op] = back or relearn(agent, op, day, old, r)
                    if now[op]: trust[op] = 1.0
                    log("returned" if back else "relearned" if now[op] else "gave_up", agent=agent, op=op, day=day)
    log("stopped", why=stopped[0]) if stopped else None
    log("done", calls=calls, spent=purse.spent, complete=not stopped)
    print("Saved", path)

if __name__ == "__main__": main()
