"""Builds the game page from a finished run. Free, no AI.

  py build_game.py runs/XXXX-ask-the-river.jsonl OUT.html
  py build_game.py --made-up OUT.html          for testing the page; it says so in a yellow bar
"""
import json, random, sys
from pathlib import Path
import ask_the_river as act3, steer
HERE = Path(__file__).parent

def real(path):
    data = {}
    for (arm, seed, op), tries in act3.chains([json.loads(l) for l in Path(path).read_text("utf-8").splitlines()]).items():
        if arm == "ask": data.setdefault(op, {})[str(seed)] = [[1 if e["right"] == 1000 else round(min(e["score"], .9999), 4), (e["analogy"] or "")[:110]] for e in tries]
    return data

def made_up():
    r, data = random.Random(4), {}
    for op in act3.RULES:
        for seed in act3.SEEDS:
            s, tries = r.uniform(.1, .6), []
            for k in range(8):
                tries.append([round(s, 4), f"a made-up river, try {k+1}" if k else ""])
                if s == 1: break
                s = r.uniform(.05, .2) if op in act3.NOISE else 1 if r.random() < .22 else min(.99, max(0, s + r.uniform(-.1, .2)))
            data.setdefault(op, {})[str(seed)] = tries
    return data

def page(data, fake, goddess=False):
    river = {op: {s: [t[0] for t in v] for s, v in d.items()} for op, d in data.items()}; c = steer.compare(river)
    d, t, gap = c["dopamine"], c["take turns"], c["dopamine minus take turns"]
    verdict = "Dopamine won." if gap >= 1 else "Dopamine lost." if gap <= -1 else "By the rule we set beforehand, that is a tie."
    finding = (f"In the test we planned beforehand, everyone had 24 tries. Dopamine brought home {d['home']:.1f} tools on average with {d['strays']:.0f} tries, taking turns {t['home']:.1f} with {t['strays']:.0f}. "
               f"{verdict} You get only 10, because with 24 almost everything comes home. The bar can creep up on noise because the AI is shown some of its mistakes and can learn them by heart. This is one AI and a small test.")
    s = (HERE/"game.template.html").read_text("utf-8")
    for a, b in (("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")), ("__NOISE__", json.dumps(act3.NOISE)), ("__FAKE__", json.dumps(fake)), ("__FINDING__", finding)):
        assert s.count(a) == 1, a; s = s.replace(a, b)
    if goddess:
        for a, b in (('<div class="intro">', '<div class="intro with">'), ("<!--goddess-->", '<figure><img src="../../img/goddess.jpg" width="1000" height="1250" alt="Black-and-white portrait of a woman as a Greek goddess, with a gold diadem, blue-green eyes and a slight smile. A tilted black band below says: Dopamine."><figcaption>Your opponent.</figcaption></figure>'),
                     ("img/vegas-card.jpg?v=4\">", "img/goddess-card.jpg\"><meta property=\"og:image:width\" content=\"1280\"><meta property=\"og:image:height\" content=\"640\"><meta property=\"og:image:alt\" content=\"Can you beat the dopamine? Ten tries, twelve rivers, two are pure noise. A goddess with a gold diadem above a band that says: Dopamine.\">"),
                     ("has not been tuned on this game.</p>", "has not been tuned on this game. The goddess is a portrait edited with AI.</p>")):
            assert s.count(a) == 1, a; s = s.replace(a, b)
    return s

if __name__ == "__main__":
    src, out = sys.argv[1:3]; fake = src == "--made-up"; goddess = "--goddess" in sys.argv; Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(page(made_up() if fake else real(src), fake, goddess), encoding="utf-8", newline="\n"); print("Built", out)
