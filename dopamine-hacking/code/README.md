# Ithaka: Dopamine Hacking, the code

The demo behind https://charlesfinney.github.io/ithaka/dopamine-hacking/, an entry in the Dr. J x Lyber holiday hackathon.
It is **not** the planned Ithaka experiment. These are small tests, not proof.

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

## Act 3, 25 December 2026

The log of Act 1 suggested that we had cut the AI off. Answers with a program stopped at about 4,100 tokens; the failures hit the 12,000-token limit or lost the connection. So `ask_the_river.py` ran it again, streamed, on the six old rules, four new ones and two that are pure noise. The questions and the bar for each answer are written at the top of that file. Questions 1 and 2 were fixed before the first call. Question 3 (`hold`) was added minutes after the run began, before a score had been read.

| Copy | Rules solved within four tries, of 40 | Answers without a program |
|---|---|---|
| `short`: the old limit of 12,000 tokens | 13 | 112 of 131 |
| `think`: up to 32,000 tokens of thinking | 36 | 0 of 71 |
| `ask`: also picks its own next examples | 38 | 2 of 140 |
| `hold`: also keeps up to three ideas per try | 40 | 6 of 128 |

- More room to think made a clear difference. It came with `reasoning_effort: high`, so the two can't be separated. Asking and holding several ideas are ties by the bar set for them, with little room left above 36.
- 185 of the 339 answers with more room still ran into the 32,000-token ceiling. On the ten rules, answers that stopped by themselves were right 106 of 129 times, answers at the ceiling 10 of 82. Harder rules also take longer.
- `short` is not a copy of 23 December: it also streams, and it gave no program far more often (112 of 131 against 17 of 45). With it, the new rules were easier than the old ones: 7 of 16 against 6 of 24.
- `hold` wrote three programs in 50 of its 64 tries on the ten rules. The computer drops those that miss an example already seen and sends one to the check.
- Chains of the tools `hold` kept: 200 of 200 right at every depth up to 16. Its unchecked first tries: 75% at one step, 4% at sixteen. With tools missing, equally checked chains of sixteen reach 35% (`think`) and 57% (`ask`).
- `every_list.py`: all 129 kept tools are right on all 1,000,000 possible lists.
- Rule 1 is a sandpile. None of the 16 first tries solved it. It was solved 9 times, always on a later try: 8 times the AI had named a sandpile or chip-firing, once a chain of firing neurons. It named a sandpile 7 more times and failed. Every later try is told to stray, so there is no control for the straying itself. This was noticed afterwards.
- `steer.py` replays the recorded tries of `ask` under different ways of steering. With 24 strays: dopamine 9.75 tools of 10 on average, taking turns 9.97, chasing surprise 9.81. A tie by the bar set beforehand. Dopamine falls behind taking turns in about one river in five and almost never gets ahead. It stops after 15 strays and spends 6.5 of them on noise; taking turns uses 22 and spends 13.3. Given the same number of strays as dopamine, taking turns brings home 9.53. Always straying where the best try scored highest, which was not part of the plan, brings home 9.80.
- After a miss the AI sees four of its mistakes, and these come from the lists that also give the practice score. It can learn those by heart, so practice scores drift upwards even for noise. The check uses fresh lists, so this can't bring a wrong tool home.
- The run stopped after four minutes because the key had reached its own spending limit. It carried on from the recorded tries; no rule got a second first try.
- Claude wrote the four new rules. The model may know similar puzzles from its training.
- Estimated cost: $12.30 at list prices.

## Logs in `runs/`

| File | What it is |
|---|---|
| `20261223-153325-*` | First start. It could not connect because of an expired certificate on the PC. No answers. Its cost figure is the script's worst-case guess. |
| `20261223-154414-*` | Act 1, the first complete run |
| `20261223-162555-river-live` | Act 2 |
| `20261225-165652-ask-the-river` | Act 3, all 176 rules |

## Run it

It needs Windows, Python 3.12 or newer, and Ubuntu in WSL. Code written by the model runs only inside Ubuntu, without internet or access to Windows files.

| What | Command |
|---|---|
| Free rehearsal with hand-written answers, no AI | `py all_in.py --rehearse` |
| Real run, at most $4.50 of Lyber credit | `py all_in.py` |
| Tests, free | `py test_demo.py`, `py test_river.py` and `py test_ask.py` |
| Act 3, at most $60 of Lyber credit | `py ask_the_river.py` |
| Replay the steering, free | `py steer.py runs/20261225-165652-ask-the-river.jsonl` |
| Try every kept tool on all 1,000,000 lists, free | `py every_list.py runs/20261225-165652-ask-the-river.jsonl` |

The real run asks for the Lyber key, hides it and never saves it.

## What differs from the PC version

- All files sit in one folder here, so three folder paths were changed and `build_race.py` skips the Act 2 log when it looks for Act 1 runs.
- On the PC, `stray.py` also got two lines that point Python to a clean certificate list. The experiment itself is the same.
- `template.html` is the first look of the results page. The public page shows the same data in a new design, with the findings and limits added by hand.

Claude, an AI from Anthropic, wrote much of the code.
