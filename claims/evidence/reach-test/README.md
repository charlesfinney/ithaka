# Maze test 4: do checked tools reach deeper than unchecked ones? (H1, 2026-12-28)

**No. H1 failed in a world with room to win.** The best checked agent tied with plain success rates (-0.3 +- 0.9 points). The room was real: perfect checks of the tools it had already tried would have won 11 points.

Rules: `PLAN.md`, fixed before the run, fingerprint posted in the project thread, not registered publicly. 800 fresh seeds (6000 to 6799), run once. Share of tasks solved at depth 6 to 8, practice up to depth 3, equal compute. 99% intervals of same-seed differences.

The raw files are compressed. `HASHES.txt` holds the fingerprints of the uncompressed files.

## Verdicts, main world
| Rule | Checked agent minus | Points | Verdict |
|---|---|---|---|
| P1 | every tool that ever worked | +9.5 +- 0.9 | Passed |
| P1 | most-used tools (library) | +2.0 +- 0.9 | Passed |
| P1 | plain success rates | -0.3 +- 0.9 | **Failed** |
| P2 | slower decay than all tools (log slope -0.058 against -0.085) | +0.027 (0.024 to 0.030) | Passed |
| P3 | its own trials, planned by plain rates | -0.2 +- 0.2 | **Failed** |
| P3 | test trials without certificates | +0.1 +- 0.8 | **Failed** |
| **H1** | needs P1 and P2 | | **Failed** |

Certified tools first, estimates only at gaps: -0.3 +- 0.8 against plain rates. Failed.
Certified tools only (the wording of paper 6.2): 12.5% solved against 72.3%. Failed; 77% of its tasks ended at a gap.

## Fairness
| Check | Result |
|---|---|
| Room: true rates minus plain rates | 14.2 +- 0.8 (bar: 10) |
| Of that, winnable by perfect checks of tried tools | 11.0 +- 0.8 |
| Planning minus one step at a time, true rates known | 16.9 +- 0.6 |
| World chosen before any checked agent ran | yes, by `SELECTION.md` |
| Settings tried | checked agent 648, rivals 24 to 48 |

## Why the checks lost
A trial cost as much as an average stray (17 units), so 5,000 units bought about 290 trials if nothing else happened. Twenty tools matter. Trials spent on proof are not spent on discovery.
Tuning saw this: the best checked agent spent 7% on trials and held 2 certificates; the certified-first agent held none. **So the tie is a tie with an agent that hardly checks.**
Agents forced to certify did worse (added after the run, `posthoc.txt`):

| Share of compute for checks | Certificates (correct) | Against plain rates |
|---|---|---|
| 15% | 6.5 (5.8) | -13.2 +- 1.1 |
| 30% | 12.4 (10.9) | -6.0 +- 1.0 |
| 50% | 17.3 (13.7) | -5.7 +- 1.1 |

## Other worlds (secondary, no verdict)
| World | Room | Checked minus plain rates | Checked minus its own trials planned by rates |
|---|---|---|---|
| 7,000 units | 10.3 +- 0.7 | +1.0 +- 0.8 | +0.3 +- 0.1 |
| 14,000 units | 3.7 +- 0.4 | +1.6 +- 0.4 | +0.4 +- 0.1 |
| 30,000 units | 1.2 +- 0.2 | +0.4 +- 0.2 | +0.2 +- 0.1 |
| 4 weak keys per door | 20.9 +- 0.9 | +0.2 +- 0.9 | 0.0 +- 0.1 |
| Trivia colours | 24.8 +- 0.8 | -0.2 +- 1.0 | -0.2 +- 0.2 |
| Spare keys, so recovery is possible | 30.2 +- 1.0 | +4.6 +- 1.2 | -0.7 +- 0.2 |
| Cheap trials (5 units instead of 17) | 14.2 +- 0.8 | **+5.8 +- 0.9** | +0.2 +- 0.1 |

- **Checks pay when a trial is cheap.** At 5 units per trial the checked agent also beat test trials without certificates (+3.6 +- 0.8), but that rival had fewer settings to choose from.
- **The trials do the work, not the certificate.** Planning by plain rates on the same trials gives the same score within 0.7 points everywhere.
- Recovery: with spare keys the checked agent rescued 27.5% of the tasks with a failure, plain rates 28.2%. The recovery half of H1 found no support here.
- The gap rule (paper 3.8) changed nothing measurable in any world.

## Red team
1. **"The world was picked to make checks fail."** The selection rule looked only at plain rates and true rates. It took 5,000 units because 7,000 missed the entry bar by a hair (11.4 +- 2.1 on selection seeds). At 7,000 the checked agent leads by 1.0 +- 0.8 and would pass P1. This attack holds in part: the verdict turns on the budget. The size does not: at normal trial prices without spare keys, no lead exceeds 1.6 points.
2. **"The rival is not plain."** It holds: these success rates start sceptical (an untried pair works 15% of the time). Against wins over tries the checked agent leads by 6.3 +- 1.0; against the formula of test 2 by 17.9 +- 1.4. But a sceptical starting belief costs nothing and buys the same protection, so the stronger rival is the right one.
3. **"Toy world, one author."** It holds. The cut of a task into tools is given by hand, one author wrote world, agents and rivals, and operators fail independently. Where a tool fails only in certain contexts, a check could catch what an average rate hides. This test says nothing about that.

## What follows
- H1 as written fails here. A narrower claim fits the data and still needs its own test: dedicated testing pays when a trial costs much less than practice.
- By the paper's own rule (6.2, item 9), the certificate leaves the maze design.
- Room to win is necessary, not sufficient. The entry check should also ask whether the budget can pay for the checks.

Rerun: `python3 ladder.py 2; python3 tune.py WORLD...; python3 run.py 6000 6799 OUT; python3 analyze.py OUT; python3 posthoc.py`. Seeds 6000 to 6002 reproduce exactly. `practice/steel.py` is the early wide search and needs the code as it stood then.
