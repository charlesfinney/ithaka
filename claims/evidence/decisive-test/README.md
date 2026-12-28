# Maze test 5, the decisive test: trials or certificates? (2026-12-28)

**Testing pays when trials are cheap. The certificate adds nothing worth its cost.** The narrowed H1 held in this toy world. The certificate missed its mark in all three worlds.

Worlds: `SELECTION.md`. Pass marks: `RULES.md`, written before any testing agent was tuned. Freeze: `PLAN.md`, fingerprint posted in the project thread, not registered publicly. 800 fresh seeds (7000 to 7799), run once. Points of tasks solved at depth 6 to 8, equal compute, 99.67% intervals of same-seed differences.

The raw files are compressed. `HASHES.txt` and `HASHES-results.txt` hold the fingerprints of the uncompressed files.

## Verdicts
| World | R1 Testing pays: tested tools minus... | R2 Certificate adds something: checked tools minus... |
|---|---|---|
| Cheap trials (5 units, not 17) | plain success rates **+5.1 +- 1.0**. Passed | trials without a label -0.4 +- 0.8; own trials, label ignored +0.2 +- 0.1. **Failed** |
| Tools that fail in one of four situations, normal price | plain rates +6.6 +- 0.8; rates kept per situation +1.0 +- 0.8. Passed, by little | -1.5 +- 0.8; +0.3 +- 0.2. **Failed** |
| Both | plain rates **+12.1 +- 0.8**; rates per situation **+6.5 +- 0.8**. Passed | -1.3 +- 0.7; 0.0 +- 0.1. **Failed** |

R2 needed a lead of at least 1 point over both. Its largest lead in these worlds was 0.3.
Tested tools = the system that runs trials and counts results, with no pass or fail label. It scored best on practice seeds in all three worlds.

**The checked tools did beat plain success rates everywhere:** +4.7 +- 1.0, +5.1 +- 0.9 and +10.8 +- 0.8. Read alone, that looks like a win for certificates. The two controls show where it comes from: the trials, and counting per situation.

| Solved, depth 6 to 8 | Cheap | Situations | Both |
|---|---|---|---|
| Plain success rates | 72.8 | 68.9 | 68.9 |
| Rates per situation, no trials | - | 74.5 | 74.5 |
| Trials, no label | 77.9 | 75.5 | 81.0 |
| Trials and certificates | 77.6 | 74.0 | 79.7 |
| True rates known | 86.7 | 86.7 | 86.7 |

## Price of a trial (secondary, no verdict, 5,000 units)
| Price | Trials without label minus plain rates | Certificate minus its own trials |
|---|---|---|
| 2 | +6.3 +- 0.9 | +0.8 +- 0.2 |
| 5 | +5.1 +- 1.0 | +0.2 +- 0.1 |
| 10 | +1.9 +- 1.0 | +0.1 +- 0.1 |
| 17 (an average stray) | +0.2 +- 1.0 | -0.6 +- 0.3 |

## Fairness
- Room to win, measured on the scored seeds: 13.9 +- 0.9 in the cheap world, 12.2 +- 0.7 over rates per situation in the other two.
- The situation world got its budget from a rule that never looked at a testing agent. The budget can pay for the checks.
- Certificates could choose among 192 settings, every rival among 96. They got a missing setting after the first rehearsal; that raised them by up to 1.4 points on practice seeds and changed no verdict.

## Red team
1. **"The rates are honest here by construction."** Holds. The agents count real outcomes, so a label can add little. A language model that misjudges its own confidence is a different case. There a hard check may help, and this test says nothing about it.
2. **"The agents see the situation."** Holds. Every agent is told which of four situations a door is in. Where nobody knows what makes a tool fail, counting per situation is impossible. Untested.
3. **"Trials without a label are checks under another name."** Holds in part. The best systems in two worlds ran a quota: try each promising tool 2 to 4 times. That is checking. What failed is the pass/fail verdict and the wait for it, not the act of testing.
Also: one toy world family, and one author for world, agents and rivals.

## What follows
- H1, narrowed: held in one toy world. The gain grows as trials get cheaper and vanishes at the price of an average stray.
- The certificate has not earned a place in the maze design, by the rule fixed beforehand. The label goes; the trials stay.
- What a tool should carry is its record: how often it was tried, in which situation, with what result. That fits the Leibniz-Bocker idea that every pattern records how it was built. The pass/fail tiers (tag, certificate, native) are this project's own addition, not part of the published framework.

Rerun: `ladder.py`, `tune.py WORLD FAMILY...`, `run.py 7000 7799 OUT`, `analyze.py OUT`. Seeds 7000 and 7001 reproduce exactly.
