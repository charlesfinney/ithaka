"""Builds the page from the ledger, and freezes editions.

  python claims/build.py                          rebuild claims/index.html
  python claims/build.py --edition "what changed" freeze the claims as the next edition, then rebuild
"""
import argparse, datetime, html, json, re, sys
from pathlib import Path
import gate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = "https://github.com/charlesfinney/ithaka"
SITE = "https://charlesfinney.github.io/ithaka/"
TITLE = "What we know, what broke · Ithaka"
ABOUT = "Every bet behind Ithaka, a machine that wants to know: what held up, what a simpler rule beat, what failed and what would prove us wrong."
LABEL = {"held": "Held up", "beaten": "Works, but a simpler rule wins", "no-gain": "No gain seen", "broke": "Failed", "open": "Not tested yet"}
COUNT = {"held": "held up", "beaten": "work, but lose to a simpler rule", "no-gain": "showed no gain", "broke": "failed", "open": "still open"}
esc = html.escape


def load(name):
    return json.loads((HERE / name).read_text("utf-8"))


def day(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d:%B %Y}"


def changes(old, new):
    """What moved between two editions, in plain words."""
    a, b = {c["id"]: c for c in old}, {c["id"]: c for c in new}
    out = [f"{i} added: {LABEL[b[i]['status']].lower()}." for i in b if i not in a]
    out += [f"{i} withdrawn." for i in a if i not in b]
    for i in b:
        if i in a and a[i]["status"] != b[i]["status"]:
            out.append(f"{i} moved from “{LABEL[a[i]['status']].lower()}” to “{LABEL[b[i]['status']].lower()}”.")
        elif i in a and a[i] != b[i]:
            out.append(f"{i} reworded or given new evidence, same standing.")
    return out


def tested(c):
    if c["repeated_by"]:
        return "Repeated by " + ", ".join(f'<a href="{esc(r["link"])}">{esc(r["name"])}</a>' for r in c["repeated_by"])
    return "Tested by us" if c["status"] != "open" else "Waiting for a test"


def claim(c):
    files = "".join(f'<li><a href="{REPO}/blob/main/{esc(e["file"])}">{esc(e["file"].removeprefix("claims/evidence/").removeprefix("dopamine-hacking/code/"))}</a></li>' for e in c["evidence"])
    rules = "".join(f'<li><a href="{REPO}/blob/main/{esc(e["file"])}">{esc(e["file"].removeprefix("claims/evidence/"))}</a></li>' for e in c.get("rules", []))
    rules = f"\n  <details open><summary>Rules fixed before the test</summary><ul>{rules}</ul></details>" if rules else ""
    return f"""<article class="claim" id="{c['id']}">
  <p class="mark {c['status']}">{LABEL[c['status']]}</p>
  <h3>{esc(c['statement'])}</h3>
  <p class="result">{esc(c['result'])}</p>
  <dl>
    <div><dt>Where it stops</dt><dd>{esc(c['limits'])}</dd></div>
    <div><dt>Best rival</dt><dd>{esc(c['rival'])}</dd></div>
    <div><dt>What would prove it wrong</dt><dd>{esc(c['falsified_if'])}</dd></div>
  </dl>
  <details><summary>Evidence: {len(c['evidence'])} {'file' if len(c['evidence']) == 1 else 'files'}</summary><ul>{files}</ul></details>{rules}
  <p class="meta">{tested(c)} · since {day(c['since'])} · <a href="#{c['id']}">{c['id']}</a></p>
</article>"""


def page():
    claims = load("claims.json")
    editions = load("editions/index.json")
    now = editions[-1]
    n = len(claims)
    order = [c for s in LABEL for c in claims if c["status"] == s]
    word = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty")[n] if n < 21 else str(n)
    level = lambda x: ", ".join(c["id"] for c in order if any(k.get("level") == x and "±" in k["says"] for k in c["checks"]))
    outside = sum(bool(c["repeated_by"]) for c in claims)
    tally = "".join(f'<li class="{s}"><b>{sum(c["status"] == s for c in claims)}</b>{COUNT[s]}</li>' for s in LABEL)
    past = ""
    for i in range(len(editions) - 1, -1, -1):
        e = editions[i]
        moved = changes(load(f"editions/{i}.json"), load(f"editions/{i + 1}.json")) if i else []
        items = f"<ul>{''.join(f'<li>{esc(m)}</li>' for m in moved)}</ul>" if moved else ""
        past += f'<li><b><a href="editions/{e["edition"]}.json">Edition {e["edition"]}</a>, {day(e["date"])}</b><p>{esc(e["note"])}</p>{items}</li>'
    seal = re.search(r'<svg class="seal".*?</svg>', (ROOT / "legal.html").read_text("utf-8"), re.S).group(0)
    icon = re.search(r'<link rel="icon"[^>]*>', (ROOT / "legal.html").read_text("utf-8")).group(0)
    return f"""<!DOCTYPE html>
<!-- Made by claims/build.py from claims/claims.json. Change those, not this file. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<meta name="description" content="{ABOUT}">
<meta property="og:type" content="website">
<meta property="og:title" content="{TITLE}">
<meta property="og:description" content="{ABOUT}">
<meta property="og:url" content="{SITE}claims/">
<meta property="og:image" content="{SITE}img/ithaka-card.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{SITE}claims/">
<link rel="alternate" type="application/json" href="claims.json" title="The claims as data">
{icon}
<style>
  :root {{ color-scheme: light; --red: #B81C1C; --ink: #111826; --gray: #4B5462; --prep: #D87705; --bg: #F9F9FB; --line: #D7D9DF; --forest: #1C3F1B; --indigo: #515070; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--ink); font: 14px/1.7 "Helvetica Neue", Helvetica, Arial, sans-serif; padding: 48px 24px; }}
  .sheet {{ max-width: 1180px; margin: 0 auto; background: #fff; padding: 56px 64px; }}
  a {{ color: var(--red); text-underline-offset: 3px; }}
  a:hover {{ color: #8F1515; }}
  a:focus-visible, summary:focus-visible {{ outline: 2px solid var(--indigo); outline-offset: 2px; }}
  .lockup {{ display: flex; align-items: center; gap: 16px; padding-bottom: 16px; border-bottom: 3px solid var(--red); }}
  .seal {{ width: 56px; height: 56px; flex: none; }}
  .lockup b {{ display: block; font-size: 20px; line-height: 1.3; color: var(--forest); }}
  .lockup em a {{ color: var(--forest); text-decoration-thickness: 1px; }}
  .back {{ display: inline-block; padding: 11px 0; color: var(--ink); font-weight: bold; font-size: 13px; text-decoration: none; }}
  h1 {{ font-size: clamp(30px, 4.4vw, 46px); line-height: 1.12; letter-spacing: -.015em; margin: 24px 0 20px; text-wrap: balance; }}
  .lede {{ font-size: 18px; line-height: 1.6; max-width: 62ch; margin: 0 0 14px; }}
  .plain {{ max-width: 68ch; margin: 0 0 14px; }}
  h2 {{ font-size: 20px; line-height: 1.3; margin: 56px 0 16px; padding-bottom: 8px; border-bottom: 3px solid var(--red); }}
  .tally {{ list-style: none; display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); padding: 0; margin: 32px 0 0; border-top: 1px solid var(--line); }}
  .tally li {{ padding: 14px 16px 0 0; line-height: 1.4; color: var(--gray); }}
  .tally b {{ display: block; font-size: 40px; line-height: 1.1; color: var(--ink); font-variant-numeric: tabular-nums; }}
  .tally .held b {{ color: var(--forest); }} .tally .beaten b {{ color: #A85A00; }} .tally .broke b {{ color: var(--red); }}
  .claim {{ padding: 32px 0; border-bottom: 1px solid var(--line); scroll-margin-top: 16px; }}
  .claim h3 {{ font-size: 24px; line-height: 1.25; letter-spacing: -.01em; margin: 0 0 12px; max-width: 34ch; text-wrap: balance; }}
  .mark {{ display: inline-block; margin: 0 0 14px; padding: 3px 10px; font-size: 13px; line-height: 1.5; font-weight: bold; color: #fff; background: var(--gray); }}
  .mark.held {{ background: var(--forest); }} .mark.beaten {{ background: var(--prep); color: var(--ink); }} .mark.broke {{ background: var(--red); }}
  .mark.open {{ background: #fff; color: var(--ink); outline: 1px solid var(--ink); outline-offset: -1px; }}
  .result {{ font-size: 16px; line-height: 1.6; max-width: 68ch; margin: 0 0 20px; }}
  dl {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px 32px; margin: 0 0 16px; }}
  dt {{ font-weight: bold; }} dd {{ margin: 2px 0 0; color: var(--gray); line-height: 1.6; }}
  summary {{ cursor: pointer; font-weight: bold; padding: 10px 0; }}
  details ul {{ margin: 0 0 8px; padding-left: 20px; overflow-wrap: anywhere; }}
  .meta {{ margin: 0; font-size: 13px; color: var(--gray); }}
  pre {{ margin: 0 0 14px; padding: 14px 16px; background: var(--ink); color: #F3F4F6; font: 13px/1.6 Consolas, Menlo, monospace; overflow-x: auto; }}
  .editions {{ list-style: none; padding: 0; margin: 0; }} .editions p, .editions ul {{ margin: 0 0 14px; color: var(--gray); max-width: 68ch; }}
  footer {{ margin-top: 48px; padding-top: 20px; border-top: 1px solid var(--line); font-size: 12px; color: var(--gray); display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px 24px; }}
  footer a {{ color: inherit; }}
  @media (max-width: 860px) {{
    body {{ padding: 0; }} .sheet {{ padding: 28px 16px; }}
    dl {{ grid-template-columns: minmax(0, 1fr); }}
    .tally {{ grid-template-columns: minmax(0, 1fr); margin-top: 24px; }}
    .tally li {{ display: flex; align-items: baseline; gap: 14px; padding: 8px 0; border-bottom: 1px solid var(--line); }}
    .tally b {{ font-size: 28px; min-width: 24px; }}
  }}
</style>
</head>
<body>
<div class="sheet">
<div class="lockup">{seal}<div><b>Orbis Tertius Neolab</b><em><a href="https://en.wikipedia.org/wiki/Tl%C3%B6n,_Uqbar,_Orbis_Tertius" target="_blank" rel="noopener">everything real was made up first</a></em></div></div>
<a class="back" href="../">← Ithaka</a>
<main>
<h1>What we know, what broke</h1>
<p class="lede">We are building a machine that wants to know: dopamine to learn, an alarm to try something new, serotonin for patience, stress to know when to stop. A dream that size has to survive its own tests. These are the {word} bets it rests on, and how each one stands today.</p>
<p class="plain">The signals are analogies in math, not claims about the brain. Nobody outside the project has repeated {'any of these results yet' if not outside else f'more than {outside} of these results yet'}, so read every result as “tested by us”.</p>
<ul class="tally">{tally}</ul>

<h2>The {word} bets</h2>
{chr(10).join(claim(c) for c in order)}
<p class="plain" style="margin-top:24px">Ranges are 95% confidence intervals in {level(95)}, 99% in {level(99)} and 99.67% in {level(99.6667)}, where three worlds gave three chances to win. One small test is not on the list: a penalty on familiar ideas had no measurable effect. The <a href="{REPO}#the-second-test-a-budget-that-can-run-dry-and-doors-that-change">README</a> has the numbers.</p>

<h2>Break one of these</h2>
<p class="plain">Take a claim, run our code or write your own, and send us what you find in an <a href="{REPO}/issues">issue</a>. If your result holds, your name goes on the claim, whichever way it falls. Charles Finney, Nathanael J. Bocker and the AI that wrote much of the code don't count as outsiders.</p>
<p class="plain">This command recalculates the key numbers on this page from the raw data. It needs Python and nothing else.</p>
<pre>git clone {REPO}
cd ithaka
python claims/gate.py</pre>
<p class="plain">The gate stays closed if a number does not match its data, an evidence file has changed, or a loss is missing from the claim it belongs to. It cannot tell whether we built a fair test. That part needs you. The <a href="claims.json">claims are also available as data</a>, and the <a href="{REPO}/tree/main/claims/evidence">evidence</a> holds the code, the plans and every run.</p>

<h2>Editions</h2>
<p class="plain">A change to any claim makes a new numbered edition. Old editions never change, so you can cite one and it will still say the same thing next year.</p>
<p class="plain"><b>Cite this one:</b> Finney, C. and Bocker, N. J. ({now['date'][:4]}). Ithaka: what we know, what broke. Edition {now['edition']}, {day(now['date'])}. <span style="overflow-wrap:anywhere">{SITE}claims/editions/{now['edition']}.json</span></p>
<ul class="editions">{past}</ul>
</main>
<footer><span>Ithaka · Charles Finney &amp; Nathanael J. Bocker · Orbis Tertius Neolab</span><span><a href="{REPO}">GitHub</a> · <a href="../legal.html">Impressum &amp; privacy</a></span></footer>
</div>
</body>
</html>
"""


def write(path, data):
    path.write_text(data if isinstance(data, str) else json.dumps(data, indent=1, ensure_ascii=False) + "\n", "utf-8", newline="\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(); ap.add_argument("--edition", metavar="NOTE")
    note = ap.parse_args().edition
    claims = load("claims.json")
    for c in claims:                       # a newly cited file has an empty hash: fill it in once
        for e in c["evidence"] + c.get("rules", []):
            e["sha256"] = e["sha256"] or gate.sha(ROOT / e["file"])
    write(HERE / "claims.json", claims)
    if note:
        index = load("editions/index.json") if (HERE / "editions/index.json").exists() else []
        if index and index[-1]["sha256"] == gate.canonical(claims):
            sys.exit("Nothing changed since the last edition.")
        report = []
        for c in claims:
            gate.check_claim(c, report)
        if report:
            sys.exit("Not frozen, the claims do not hold:\n" + "\n".join(f" - {r}" for r in report))
        k = len(index) + 1
        write(HERE / f"editions/{k}.json", claims)
        write(HERE / "editions/index.json", index + [{"edition": k, "date": datetime.date.today().isoformat(), "note": note, "sha256": gate.canonical(claims)}])
        print(f"Edition {k} frozen.")
    write(HERE / "index.html", page())
    print("Page rebuilt.")
