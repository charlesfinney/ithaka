# Maze test 3: does expected reuse rank strays better than learning progress alone?

Written 2026-12-28, before the scored run. Not registered publicly. Code: world.py, run.py, analyze.py. Settings: tuning.json. HASHES.txt fixes all files.

## Claim under test (H3)
At equal compute, strays ranked by expected reuse solve more deep tasks than strays ranked by learning progress alone.

## World
See the header of world.py. Agents practise on depth 1 to 3 and are scored on depth 6 to 8. Rules change halfway. Total budget: 30,000 units (steps walked plus planner cells looked up), equal for all.
Main: 40 blueprints of future tasks match the final tasks. No warning: the final tasks need other colours than the blueprints show. No trivia: cupboards show only useful colours.

## Agents
none, random, lp (expected narrowing), lpc (narrowing per cost), bcount (narrowing x how often the colour appears in the blueprints, per cost), pcount (narrowing x past use, per cost), reuse (narrowing x forecast use in plans through the blueprints, per cost), reuse_free (reuse, with 20% of stray budget on lp), oracle (true future use).
reuse_unbilled is a diagnosis: the forecast costs nothing.

## Tuning
Practice seeds 0 to 79, 12 settings for each straying agent (tune.py). Rehearsal on seeds 200 to 299 (raw/rehearsal.jsonl).

## Go/no-go, on the rehearsal seeds
1. With true rates, planning beats one step at a time by at least 10 points at depth 6 to 8: 18.0 +- 1.7. Passed.
2. The oracle beats none (+45.9 +- 1.3) and lp (+5.1 +- 1.6). Passed.

## Scored run
Seeds 5000 to 5199, once. Measure: share of 120 fresh tasks at depth 6 to 8 solved after training (40 per depth). 99% t intervals of same-seed differences.
- R1: Main, reuse beats lp and lpc. Both intervals above 0.
- R2: Main, reuse beats bcount and pcount. Both intervals above 0.
- R3: No warning, reuse_free minus lp: whole interval above -4 points.
Verdicts: R1 fails: drop reuse from the definition and keep narrowing per unit of budget. R1 passes, R2 fails: measure reuse by a plain count. R3 fails: limit any claim to worlds where future tasks can be sampled. All pass: H3 holds in one toy world.

## Secondary, no verdict
S1: Main, bcount against lp and lpc. Rank correlation of forecast and later use; budget share on dull and noisy cupboards; deep operators known; success by depth; score with certified operators only; reuse_unbilled.

## What the rehearsal already suggests
All three rules probably fail: reuse ties lp (0.0 +- 1.8), loses to bcount (-2.7 +- 1.4), and reuse_free falls 12 points behind in the no-warning world. bcount beats lp. The design was not changed afterwards, except for adding reuse_unbilled and naming S1.

## Design choices made on practice seeds
- An early version listed the needed keys in door order, which leaked the answer. Fixed by shuffling. Results before the fix are void.
- With one spare key per room, planning beat one step at a time by only 3.4 points and check 1 failed. Final tasks now hold no spare keys; practice tasks still do.
- "Certified" here means 90% belief in a success rate above 0.7. Test 2 used a stricter bar.
- Narrowing means the expected drop in the belief's standard deviation, a stand-in for the certified interval.
- Not run: the adaptation probe for fractured networks.
