# Ithaka: Dopamine Hacking, the code

The demo behind https://charlesfinney.github.io/ithaka/dopamine-hacking/, an entry in the Dr. J x Lyber holiday hackathon.
It is **not** the planned Ithaka experiment. One set of runs proves nothing.

**Act 1.** A model gets six hidden rules and 20 examples of each, and writes a small program for each rule. If the first try fails, it strays: it looks for a mechanism in a distant field and builds the program from that. One copy uses a dopamine-like signal to choose where to stray next. The other gives every rule the same number of strays. A tool is kept only if it gets 1,000 of 1,000 fresh lists right.

**Act 2.** The kept tools are used for 100 simulated days while the rules change. Three copies forget in different ways.

## Result of the real run, 23 December 2026

| | With dopamine | Without |
|---|---|---|
| Tools kept | 1 of 6 | 1 of 6 |
| Strays used | 17 | 16 |
| Answers without a program | 6 of 23 | 11 of 22 |
| Estimated cost | $0.27 | $0.35 |

| Act 2 | Wrong answers of 1,000 |
|---|---|
| Never forgets | 300 |
| Forgets what it does not use | 300 |
| Forgets what stops working | 40 |

- Act 1 was a tie. Dopamine did not win.
- Both copies kept the tool for rule 3, which `world.py` builds from a mileage counter. Both named an odometer. This match was noticed after the run.
- Only one tool came home and it was used every day, so the second copy in Act 2 had nothing to forget.
- The first two copies in Act 2 cannot notice a changed rule, by design. It is not a fair contest.

## Logs in `runs/`

| File | What it is |
|---|---|
| `20261223-153325-*` | First start. It could not connect because of an expired certificate on the PC. No answers. Its cost figure is the script's worst-case guess. |
| `20261223-154414-*` | Act 1, the first complete run |
| `20261223-162555-river-live` | Act 2 |

## Run it

It needs Windows, Python 3.12 or newer, and Ubuntu in WSL. Code written by the model runs only inside Ubuntu, without internet or access to Windows files.

| What | Command |
|---|---|
| Free rehearsal with hand-written answers, no AI | `py all_in.py --rehearse` |
| Real run, at most $4.50 of Lyber credit | `py all_in.py` |
| Tests, free | `py test_demo.py` and `py test_river.py` |

The real run asks for the Lyber key, hides it and never saves it.

## What differs from the PC version

- All files sit in one folder here, so three folder paths were changed and `build_race.py` skips the Act 2 log when it looks for Act 1 runs.
- On the PC, `stray.py` also got two lines that point Python to a clean certificate list. The experiment itself is the same.
- `template.html` is the first look of the results page. The public page shows the same data in a new design, with the findings and limits added by hand.

Claude, an AI from Anthropic, wrote much of the code.
