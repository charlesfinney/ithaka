"""The whole show with one command: Act 1 (with and without dopamine), Act 2 (the river turns), then the page.

You type the key here. It is hidden, never saved, and passed only to the runs.
  python all_in.py              real: at most $2 + $2 + $0.50 = $4.50
  python all_in.py --rehearse   free, no key, no internet
If Act 2 fails, Act 1 is already saved and the page is still built.
"""
import getpass, json, os, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).parent
DEMO = HERE
CAP = 2.00
rehearse = "--rehearse" in sys.argv
env = dict(os.environ, PYTHONIOENCODING="utf-8"); env.pop("LYBER_API_KEY", None)
if not rehearse:
    key = "".join(c for c in getpass.getpass("Paste the Lyber key (you will not see it), then press Enter: ") if c.isprintable()).strip()
    if not key.startswith("lyber_"): sys.exit("That does not look like a Lyber key, so nothing was sent.")
    if input(f"This spends at most ${2*CAP + 0.5:.2f} of Lyber credit. Type yes: ").strip().lower() != "yes": sys.exit("Nothing sent.")
    env["LYBER_API_KEY"] = key; del key

def tail(out): return (out.read_text("utf-8", "replace").strip().splitlines() or ["nothing printed"])[-1]
def saved(out): return next((Path(l[6:].strip()) for l in out.read_text("utf-8", "replace").splitlines() if l.startswith("Saved ")), None)
def start(args, out, cwd):
    return subprocess.Popen([sys.executable, "-u", *map(str, args)], stdout=out.open("w", encoding="utf-8"), stderr=subprocess.STDOUT, env=env, cwd=cwd)

(HERE/"runs").mkdir(exist_ok=True); (DEMO/"runs").mkdir(exist_ok=True)
stamp = time.strftime("%Y%m%d-%H%M%S"); jobs = {}; live = []
try:
    print("\nAct 1: straying, with and without dopamine. This can take a while. Leave this window open.\n")
    for name, extra in (("with dopamine", []), ("without dopamine", ["--no-dopamine"])):
        out = HERE/"runs"/f"{stamp}-{name.replace(' ', '-')}.txt"
        jobs[name] = (start([DEMO/"stray.py", "--exit", "--cap", CAP, *extra, *(["--pause", "0.2"] if rehearse else ["--live"])], out, DEMO), out)
        live.append(jobs[name][0])
    while True:
        busy = any(p.poll() is None for p, _ in jobs.values())
        line = [f"{n}: {(t := o.read_text('utf-8', 'replace')).count(chr(10) + 'checked ')} tries, {t.count(chr(10) + 'home ')} tools" for n, (_, o) in jobs.items()]
        print("\r" + "   |   ".join(line) + "   ", end="", flush=True)
        if not busy: break
        time.sleep(2)
    print("\n"); total, held = 0.0, {}
    for name, (p, out) in jobs.items():
        path = saved(out)
        if p.returncode or not path: print(f"{name}: did not finish. Last line: {tail(out)}"); continue
        e = [json.loads(l) for l in path.read_text("utf-8").splitlines()]; total += e[-1]["spent"]; held[name] = (e[-1]["tools"], path)
        why = next((x["why"] for x in e if x["what"] == "stopped"), None)
        print(f"{name}: {e[-1]['tools']} of 6 tools, about ${e[-1]['spent']:.3f}" + (f". Stopped early: {why}" if why else ""))
    if len(held) < 2: sys.exit("Act 1 needs both runs, so the page was not built. Tell Claude what it says above.")
    best = max(held, key=lambda n: held[n][0])                         # a tie goes to the run with dopamine
    if not held[best][0]: print("\nNo tool came home, so there is no Act 2.")
    else:
        print(f"\nAct 2: the river turns, using the {held[best][0]} tools from the run {best}.")
        out = HERE/"runs"/f"{stamp}-act-2.txt"; p = start([HERE/"river.py", held[best][1], *([] if rehearse else ["--live"])], out, HERE); live.append(p)
        while p.poll() is None: print(".", end="", flush=True); time.sleep(3)
        path = saved(out)
        if p.returncode or not path: print(f"\nAct 2 did not finish, but Act 1 is safe. Last line: {tail(out)}")
        else:
            e = [json.loads(l) for l in path.read_text("utf-8").splitlines()]; total += e[-1]["spent"]
            wrong = lambda g: sum(x["wrong"] for x in e if x["what"] == "day" and x["agent"] == g)
            print(f"\nWrong answers in 100 days: never forgets {wrong('never')}, forgets the unused {wrong('unused')}, forgets what fails {wrong('trust')}.")
except KeyboardInterrupt:
    for p in live: p.terminate()
    sys.exit("\nStopped. What was already sent may still be charged.")
print(f"\nTotal about ${total:.3f}." + (" Rehearsal: not results." if rehearse else " One set of runs, not proof.") + "\n", flush=True)
r = subprocess.run([sys.executable, str(HERE/"build_race.py"), str(held["with dopamine"][1]), str(held["without dopamine"][1])], env={k: v for k, v in env.items() if k != "LYBER_API_KEY"})
print("\nDone. Tell Claude it finished." if not r.returncode else "\nThe runs are saved, but the page was not built. Tell Claude.")
