# Maze test 5, the decisive test: fixed before the scored run (2026-12-28)

Not registered publicly. HASHES.txt fixes every file; its hash was posted in the project thread before the run. The worlds follow SELECTION.md and the pass rules are those of RULES.md, unchanged.

Scored run: seeds 7000 to 7799, once. 99.67% intervals.
Worlds with a verdict: `cheap` (5,000 units, trial 5), `context` (10,000 units, 4 situations, trial 17), `both` (10,000 units, 4 situations, trial 5).
Testing system by practice score: `bench` in all three.

Selection result: 10,000 units is the largest context budget with more than 10 points of room over both agents without trials (18.8 +- 1.6 over plain rates, 12.5 +- 1.8 over rates per situation). Planning beats one step at a time by 16.2 +- 1.5. Checking every needed cell three times would cost 4,080 units, under half of the budget.

One change after RULES.md, before the run: the first tuning left out a setting for `checked` that `bench` had (how strongly a situation is pulled towards the tool's average, or the memory length). `checked` now has it and may choose among 192 settings, its rivals among 96. This favours the checks. First tuning and rehearsal: before-amendment/.

What the rehearsal (seeds 200 to 299) showed: R1 likely passes in `cheap` and `both`, unclear in `context`. R2 likely fails everywhere; the certificate adds 0.2 to 0.6 points to its own trials and trails `bench`. The scored run can overturn this; it is not a blind prediction.

Secondary, no verdict: trial prices of 2, 10 and 17 units in the 5,000-unit world; success by depth; error per tool; the prize for perfect checks (`_tried`).

Known limits: toy world, one author for world, agents and rivals; the agents are told that situations exist and see them; tools fail independently apart from the situation; the cut of a task into tools is given by hand.
