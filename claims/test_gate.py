"""Tries to sneak bad entries past the gate. Every one must be refused.   python claims/test_gate.py"""
import copy, hashlib, json, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FREEZE = "import json,gate,build;c=build.load('claims.json');i=build.load('editions/index.json');build.write(gate.HERE/f'editions/{len(i)}.json',c);i[-1]['sha256']=gate.canonical(c);build.write(gate.HERE/'editions/index.json',i);build.write(gate.HERE/'index.html',build.page())"


def claim(claims, status): return next(c for c in claims if c["status"] == status)
def outsider(c, root, name="A. Stranger"):
    e = c["evidence"][0]
    c["repeated_by"] = [dict(name=name, link="https://example.org", file=e["file"], sha256=e["sha256"])]
def invent(c, root): c["result"] += " It also cut costs by 35%."
def better(c, root): c["result"] = c["result"].replace("46", "64"); c["checks"][0]["says"] = "64 ± 18"
def twice(c, root): c["evidence"].append(copy.deepcopy(c["evidence"][0]))
def readme(c, root):
    p = "claims/evidence/pilot/README.md"
    c["evidence"].append(dict(file=p, sha256=hashlib.sha256((root / p).read_bytes()).hexdigest()))
def hide(c, root):
    a, b, rest = c["limits"].partition("After 30 free")
    loss, dot, rest = (b + rest).partition("exploration.")
    c["limits"], c["result"] = a + rest, c["result"] + " " + loss + dot

# name -> (status of the claim to spoil, how, words the gate must answer with)
LIES = {
    "a number the data do not give": ("held", better, "the data say"),
    "an invented number": ("held", invent, "no check behind it"),
    "a claim with a loss called 'held'": ("beaten", lambda c, r: c.update(status="held"), "do not support"),
    "a failure called 'no gain'": ("broke", lambda c, r: c.update(status="no-gain"), "do not support"),
    "a loss left out of the limits": ("held", hide, "must stand under limits"),
    "the same file listed twice": ("held", twice, "listed twice"),
    "a file that proves nothing": ("held", readme, "proves nothing"),
    "a made-up file": ("held", lambda c, r: c["evidence"][0].update(file="claims/evidence/none.csv"), "missing"),
    "a file from outside the evidence folders": ("held", lambda c, r: c["evidence"][0].update(file="README.md"), "outside"),
    "our own file sold as an outside repeat": ("held", outsider, "copy of our own"),
    "a co-author sold as an outsider": ("held", lambda c, r: outsider(c, r, "Nathanael J. Bocker"), "cannot count"),
    "no way to prove it wrong": ("broke", lambda c, r: c.update(falsified_if=" "), "is empty"),
    "two claims with one id": ("broke", lambda c, r: c.update(id="ithaka-001"), "used twice"),
}


def gate(root, *args):
    return subprocess.run([sys.executable, str(root / "claims/gate.py"), *args], capture_output=True, text=True, encoding="utf-8")


def fresh(tmp, name):
    root = Path(tmp) / str(abs(hash(name)))
    for part in ("claims", "dopamine-hacking/code", "language-model", "serotonin-patience"):
        shutil.copytree(ROOT / part, root / part, ignore=shutil.ignore_patterns("__pycache__", "*.npz"))
    shutil.copy(ROOT / "legal.html", root)
    (root / "README.md").write_text("x")
    return root


def lie(tmp, name):
    status, spoil, words = LIES[name]
    root = fresh(tmp, name)
    f = root / "claims/claims.json"
    claims = json.loads(f.read_text("utf-8"))
    spoil(claim(claims, status), root)
    f.write_text(json.dumps(claims, ensure_ascii=False), "utf-8")
    # The liar also rebuilds the page and the edition, so only the rule under test can stop them.
    subprocess.run([sys.executable, "-c", FREEZE], cwd=root / "claims", check=True, capture_output=True)
    r = gate(root)
    return name, r.returncode == 1 and words in r.stdout, r.stdout + r.stderr


def files(tmp, name):
    """Changes to files instead of claims."""
    root = fresh(tmp, name)
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *a], cwd=root, check=True, capture_output=True)
    if name == "changed evidence":
        p = root / "claims/evidence/pilot-rerun-80/per_seed_metrics.csv"; p.write_bytes(p.read_bytes() + b"\n"); r, words = gate(root), "changed since it was cited"
    elif name == "rules changed after they were published":
        p = root / "claims/evidence/noradrenaline-test/RULES.md"; p.write_text(p.read_text("utf-8").replace("99%", "90%", 1), "utf-8"); r, words = gate(root), "rules changed after"
    elif name == "a page edited by hand":
        p = root / "claims/index.html"; p.write_text(p.read_text("utf-8").replace("Failed", "Promising"), "utf-8"); r, words = gate(root), "does not match the ledger"
    elif name == "a reworded claim without a new edition":
        p = root / "claims/claims.json"; p.write_text(p.read_text("utf-8").replace("in one maze", "in a maze", 1), "utf-8"); r, words = gate(root), "changed since the last edition"
    else:                                   # an old edition rewritten together with its hash
        git("init", "-q", "-b", "main"); git("add", "-A"); git("commit", "-qm", "a"); git("checkout", "-qb", "b")
        p = root / "claims/claims.json"; p.write_text(p.read_text("utf-8").replace("in one maze", "in a maze", 1), "utf-8")
        subprocess.run([sys.executable, "-c", FREEZE], cwd=root / "claims", check=True, capture_output=True)
        git("add", "-A"); git("commit", "-qm", "b"); r, words = gate(root, "--base", "main"), "old evidence and editions stay"
    return name, r.returncode == 1 and words in r.stdout, r.stdout + r.stderr


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    honest = gate(ROOT)
    print(("ok      " if honest.returncode == 0 else "FAILED  ") + "the honest ledger passes")
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(lie, tmp, n) for n in LIES] + [pool.submit(files, tmp, n) for n in
                ("changed evidence", "rules changed after they were published", "a page edited by hand", "a reworded claim without a new edition", "an old edition rewritten")]
        done = [j.result() for j in jobs]
    for name, ok, said in done:
        print(("refused " if ok else "FAILED  ") + name + ("" if ok else "\n" + said))
    sys.exit(honest.returncode or not all(ok for _, ok, _ in done))
