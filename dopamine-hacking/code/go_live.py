"""One command for the real run: the same demo with and without dopamine, side by side.

You type the key here. It is hidden, never saved, and passed only to the two runs.
  python go_live.py              real, at most $2 each, $4 together
  python go_live.py --rehearse   free, no key, no internet
"""
import getpass, json, os, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).parent
CAP = 2.00
rehearse = "--rehearse" in sys.argv
env = dict(os.environ, PYTHONIOENCODING="utf-8")
if not rehearse:
    key = "".join(c for c in getpass.getpass("Paste the Lyber key (you will not see it), then press Enter: ") if c.isprintable()).strip()
    if not key.startswith("lyber_"): sys.exit("That does not look like a Lyber key, so nothing was sent.")
    if input(f"This spends at most ${2*CAP:.2f} of Lyber credit. Type yes: ").strip().lower() != "yes": sys.exit("Nothing sent.")
    env["LYBER_API_KEY"] = key; del key
(HERE/"runs").mkdir(exist_ok=True)
stamp = time.strftime("%Y%m%d-%H%M%S"); jobs = {}
for name, extra in (("with dopamine", []), ("without dopamine", ["--no-dopamine"])):
    out = HERE/"runs"/f"{stamp}-{name.replace(' ', '-')}.txt"
    args = [sys.executable, "-u", str(HERE/"stray.py"), "--exit", "--cap", str(CAP), *extra, *(["--pause", "0.2"] if rehearse else ["--live"])]
    jobs[name] = (subprocess.Popen(args, stdout=out.open("w", encoding="utf-8"), stderr=subprocess.STDOUT, env=env, cwd=HERE), out)
print("\nBoth runs have started. This can take a while. Leave this window open.\n")
try:
    while True:
        busy = any(p.poll() is None for p, _ in jobs.values())
        line = []
        for name, (_, out) in jobs.items():
            t = out.read_text("utf-8", "replace"); line.append(f"{name}: {t.count(chr(10) + 'checked ')} tries, {t.count(chr(10) + 'home ')} tools")
        print("\r" + "   |   ".join(line) + "   ", end="", flush=True)
        if not busy: break
        time.sleep(2)
except KeyboardInterrupt:
    for p, _ in jobs.values(): p.terminate()
    sys.exit("\nStopped. What was already sent may still be charged.")
print("\n"); total = 0
for name, (p, out) in jobs.items():
    lines = out.read_text("utf-8", "replace").splitlines(); saved = [l[6:] for l in lines if l.startswith("Saved ")]
    if p.returncode or not saved: print(f"{name}: did not finish. Last line: {lines[-1] if lines else 'none'}"); continue
    e = [json.loads(l) for l in Path(saved[0]).read_text("utf-8").splitlines()]; end = e[-1]; total += end["spent"]
    strays = sum(x["what"] == "checked" and x["kind"] == "stray" for x in e); why = [x["why"] for x in e if x["what"] == "stopped"]
    print(f"{name}: {end['tools']} of 6 tools, {strays} strays, about ${end['spent']:.3f}" + (f". Stopped early: {why[0]}" if why else ""))
print(f"Total about ${total:.3f}." + (" Rehearsal: not results." if rehearse else " One pair of runs, not proof.") + "\nDone. Tell Claude it finished.")
