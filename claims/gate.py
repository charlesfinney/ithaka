"""The gate. Every claim must point to real files, and every number must come out of them again.

  python claims/gate.py                    check the ledger, the evidence, the editions and the page
  python claims/gate.py --base origin/main also check that nobody rewrote old evidence or old editions
  python claims/gate.py --paper P --map M  also check that the paper still says what the ledger says

Python 3.10 or newer, no packages to install.
"""
import argparse, csv, functools, gzip, hashlib, json, math, os, re, statistics, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EVIDENCE_ROOTS = ("claims/evidence/", "dopamine-hacking/code/", "language-model/", "serotonin-patience/")
STATUSES = ("held", "beaten", "no-gain", "broke", "open")
INSIDERS = {"charles finney", "nathanael j. bocker", "nathanael bocker", "claude"}
TEXT = ("statement", "result", "limits", "rival", "falsified_if")
KEYS = {"id", "status", "since", *TEXT, "checks", "evidence", "repeated_by"}
OPTIONAL = {"rules"}                    # files that fixed the test before it ran
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
# These must be backed by a check: ranges, percentages and counts such as "1 of 6".
CLAIMED = re.compile(r"\d[\d,]*(?:\.\d+)? ± \d+(?:\.\d+)?|\d[\d,]*(?:\.\d+)?%|\d[\d,]* of \d[\d,]*")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(claims):
    return hashlib.sha256(json.dumps(claims, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


# ---------- reading the evidence ----------

@functools.lru_cache(maxsize=None)
def read(p):
    data = (ROOT / p).read_bytes()
    text = (gzip.decompress(data) if p.endswith(".gz") else data).decode("utf-8")
    if p.endswith((".jsonl", ".jsonl.gz")):
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    if p.endswith(".csv"):
        return list(csv.DictReader(text.splitlines()))
    raise ValueError(f"{p}: cannot read numbers from this kind of file")


def rows(paths):
    return [r for p in paths for r in read(p)]


def dig(row, path):
    for key in path.split("/"):
        row = row[int(key)] if isinstance(row, list) else row[key]
    return float(row)


def side(table, spec):
    """One number per seed: the mean of the named fields in the rows that match."""
    out = {}
    for r in table:
        if all(str(r.get(k)) == str(v) for k, v in spec.get("where", {}).items()):
            seed = str(r["seed"])
            if seed in out:
                raise ValueError(f"seed {seed} matches twice, so the filter is too loose")
            out[seed] = statistics.fmean(dig(r, f) for f in spec["fields"])
    if len(out) < 2:
        raise ValueError(f"the filter {spec.get('where', {})} matches {len(out)} runs")
    return out


def student_t(level, df):
    """Two-sided critical value of Student's t, by integration and bisection."""
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    f = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2)

    def inside(t, n=2000):
        h = t / n
        return 2 * h / 3 * (f(0) + f(t) + 4 * sum(f(h * i) for i in range(1, n, 2)) + 2 * sum(f(h * i) for i in range(2, n, 2)))
    lo, hi = 0.0, 50.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if inside(mid) < level else (lo, mid)
    return lo


def compute(check):
    """Returns the numbers a check yields, and its outcome: win, loss, tie or None."""
    kind = check["calc"]
    if kind == "paired":
        table = rows(check["files"])
        a, b = side(table, check["a"]), side(table, check["b"])
        if a.keys() != b.keys():
            raise ValueError("the two sides do not cover the same seeds")
        d = [a[s] - b[s] for s in a]
        mean = statistics.fmean(d)
        half = student_t(check["level"] / 100, len(d) - 1) * statistics.stdev(d) / math.sqrt(len(d))
        good = mean if check["better"] == "up" else -mean
        times = check.get("times", 1)
        return [mean * times, half * times], "win" if good > half else "loss" if good < -half else "tie"
    if kind == "mean":
        return [statistics.fmean(side(rows(check["files"]), check["a"]).values()) * check.get("times", 1)], None
    if kind == "count":
        hit = lambda where: sum(all(str(r.get(k)) == str(v) for k, v in where.items()) for r in rows(check["files"]))
        return [hit(check["where"]), hit(check["of"])] if "of" in check else [hit(check["where"])], None
    if kind == "value":
        found = [r for r in rows(check["files"]) if all(str(r.get(k)) == str(v) for k, v in check["where"].items())]
        if len(found) != 1:
            raise ValueError(f"{len(found)} records match, not 1")
        return [dig(found[0], f) * check.get("times", 1) for f in check["fields"]], None
    if kind == "run":
        script, *args = check["files"]
        done = subprocess.run([sys.executable, str(ROOT / script), *(str(ROOT / a) for a in args)],
                              capture_output=True, text=True, encoding="utf-8", timeout=300, cwd=ROOT,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if done.returncode:
            raise ValueError(f"{script} stopped with an error: {done.stderr.strip()[-200:]}")
        m = re.search(check["find"], done.stdout)
        if not m:
            raise ValueError(f"{script} no longer prints what the claim says")
        return [float(g) for g in m.groups()], None
    raise ValueError(f"unknown calculation '{kind}'")


def matches(says, values):
    """The printed numbers must be the calculated ones, rounded to the places shown. Signs are read in words."""
    shown = [n.replace(",", "") for n in NUMBER.findall(says)]
    if len(shown) != len(values):
        return False
    for text, value in zip(shown, values):
        places = len(text.split(".")[1]) if "." in text else 0
        if abs(abs(value) - float(text)) > 0.5 * 10 ** -places + 1e-9:
            return False
    return True


# ---------- the rules ----------

def check_claim(c, report):
    err = lambda m: report.append(f"{c.get('id', '?')}: {m}")
    if c.keys() - OPTIONAL != KEYS:
        return err(f"wrong fields: missing {sorted(KEYS - c.keys())}, unknown {sorted(c.keys() - KEYS - OPTIONAL)}")
    if not re.fullmatch(r"ithaka-\d{3}", c["id"]):
        err("the id must look like ithaka-001")
    if c["status"] not in STATUSES:
        err(f"unknown status '{c['status']}'")
    for k in TEXT:
        if not str(c[k]).strip():
            err(f"'{k}' is empty")

    listed, hashes = {}, set()
    for e in c["evidence"]:
        p = e["file"]
        full = (ROOT / p).resolve()
        if not p.startswith(EVIDENCE_ROOTS) or not full.is_relative_to(ROOT) or ".." in p:
            err(f"evidence outside the evidence folders: {p}")
        elif not full.is_file():
            err(f"evidence file missing: {p}")
        elif sha(full) != e["sha256"]:
            err(f"evidence file changed since it was cited: {p}")
        if p in listed or e["sha256"] in hashes:
            err(f"the same evidence is listed twice: {p}")
        listed[p] = e
        hashes.add(e["sha256"])

    for e in c.get("rules", []):
        p = e["file"]
        if not p.startswith(EVIDENCE_ROOTS) or ".." in p:
            err(f"rules outside the evidence folders: {p}")
        elif not (ROOT / p).is_file():
            err(f"rules file missing: {p}")
        elif sha(ROOT / p) != e["sha256"]:
            err(f"rules changed after they were published: {p}")

    results, used = [], set()
    for k in c["checks"]:
        says = k["says"]
        if not any(says in c[t] for t in TEXT):
            err(f"a check covers '{says}', but the claim never says it")
        unlisted = [f for f in k["files"] if f not in listed]
        if unlisted:
            err(f"a check reads files that are not listed as evidence: {unlisted}")
            continue
        used.update(k["files"])
        try:
            values, outcome = compute(k)
        except Exception as e:
            err(f"cannot recalculate '{says}': {e}")
            continue
        if k["calc"] == "paired" and not NUMBER.search(says):
            pass                            # a comparison put in words: only its outcome counts
        elif not matches(says, values):
            err(f"the claim says '{says}', the data say {[round(v, 4) for v in values]}")
        results.append((k, outcome))
    for p in listed:
        if p not in used:
            err(f"no check uses this evidence, so it proves nothing: {p}")

    covered = [k["says"] for k in c["checks"]]
    for t in TEXT:
        for number in CLAIMED.findall(c[t]):
            if not any(number in s for s in covered):
                err(f"'{number}' in '{t}' has no check behind it")

    main = [o for k, o in results if k.get("role") == "main"]
    for k, o in results:
        if o == "loss" and k.get("role") != "main" and not any(k["says"] in c[t] for t in ("limits", "rival")):
            err(f"'{k['says']}' is a loss and must stand under limits or rival")
    need = {
        "held": bool(main) and all(o == "win" for o in main),
        "beaten": "win" in main and "loss" in main,
        "no-gain": bool(c["checks"]) and "win" not in main and "loss" not in main,
        "broke": "loss" in main and "win" not in main,
        "open": True,
    }
    if c["status"] in need and not need[c["status"]]:
        err(f"the data do not support the status '{c['status']}': main results are {main}")

    ours = {e["sha256"] for e in c["evidence"]}
    for r in c["repeated_by"]:
        if {"name", "link", "file", "sha256"} - r.keys():
            err("a repeat needs name, link, file and sha256")
        elif r["name"].strip().lower() in INSIDERS:
            err(f"{r['name']} works on Ithaka and cannot count as an outside repeat")
        elif not r["file"].startswith(EVIDENCE_ROOTS) or not (ROOT / r["file"]).is_file() or sha(ROOT / r["file"]) != r["sha256"]:
            err(f"the outside result by {r['name']} is missing or changed")
        elif r["sha256"] in ours:
            err(f"the outside result by {r['name']} is a copy of our own file")


def check_editions(claims, report):
    index = json.loads((HERE / "editions/index.json").read_text("utf-8"))
    for i, e in enumerate(index, 1):
        f = HERE / f"editions/{i}.json"
        if e["edition"] != i or not f.is_file():
            report.append(f"edition {i} is missing or out of order")
        elif canonical(json.loads(f.read_text("utf-8"))) != e["sha256"]:
            report.append(f"edition {i} was changed after it was frozen")
    if not index or index[-1]["sha256"] != canonical(claims):
        report.append("the claims changed since the last edition: run python claims/build.py --edition \"what changed\"")


def check_history(base, report):
    diff = subprocess.run(["git", "diff", "--name-status", "--no-renames", f"{base}...HEAD", "--", "claims/evidence", "claims/editions", "dopamine-hacking/code/runs"],
                          capture_output=True, text=True, cwd=ROOT, check=True).stdout
    for line in diff.splitlines():
        kind, path = line.split("\t", 1)
        if kind != "A" and path != "claims/editions/index.json":
            report.append(f"old evidence and editions stay as they are: {path} was changed or deleted")
    old = subprocess.run(["git", "show", f"{base}:claims/editions/index.json"], capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    if old.returncode == 0:
        before, now = json.loads(old.stdout), json.loads((HERE / "editions/index.json").read_text("utf-8"))
        if now[:len(before)] != before:
            report.append("the list of old editions was rewritten")


def check_paper(paper, mapping, claims, report):
    flat = lambda s: re.sub(r"\s+", " ", s.replace("\\", "").replace("*", ""))
    text = flat(Path(paper).read_text("utf-8"))
    quotes = json.loads(Path(mapping).read_text("utf-8"))
    for c in claims:
        if c["id"] not in quotes:
            report.append(f"{c['id']}: the paper map does not say where the paper stands on this")
        for q in quotes.get(c["id"], []):
            if flat(q) not in text:
                report.append(f"{c['id']}: the paper no longer says '{q}'")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base"); ap.add_argument("--paper"); ap.add_argument("--map")
    a = ap.parse_args()
    report = []
    claims = json.loads((HERE / "claims.json").read_text("utf-8"))
    ids = [c.get("id") for c in claims]
    for i in sorted({i for i in ids if ids.count(i) > 1}):
        report.append(f"{i}: used twice")
    for c in claims:
        check_claim(c, report)
    check_editions(claims, report)
    if not report:
        import build
        if (HERE / "index.html").read_text("utf-8") != build.page():
            report.append("the page does not match the ledger: run python claims/build.py")
    if a.base:
        check_history(a.base, report)
    if a.paper:
        check_paper(a.paper, a.map, claims, report)
    if report:
        print("CLOSED\n" + "\n".join(f" - {r}" for r in report))
        return 1
    print(f"OPEN: {len(claims)} claims, {sum(len(c['checks']) for c in claims)} numbers recalculated from {len({e['file'] for c in claims for e in c['evidence']})} files.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
