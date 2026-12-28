# Maze test 5, the deciding test: world choice and pass rules (version 2)

Written 2026-12-28, before the learning-driven agent or the planner ran in this version of the world.

## Pass rules, unchanged from version 1
Measure: share of current tasks solved, averaged over eras 31-60. Agents compared on the same worlds. 99% t intervals.
| Rule | Learning-driven straying passes only if |
|---|---|
| D1 | it beats random straying, whole interval above 5 points |
| D2 | it beats planning for expected needs, whole interval above 5 points |
| D3 | it still leads both in the last quarter (eras 46-60), whole intervals above 0 |
PASS = D1, D2 and D3. Anything else = FAIL.
Why 5 points: test 3's lead was 2.5 and settled nothing, so "clearly" means at least twice that. It is half of the 10-point room that the paper demands (6.2, item 10).

## What changed since version 1, and what was known then
Version 1 (folder v1) went as far as tuning on practice seeds. There the learning-driven agent scored 38%, random straying 43%, the planner 76%. The comparison was unfair: the planner also did its everyday work better, because only it knew which prerequisites the current tasks needed. Now every agent does the same everyday work with the same knowledge. Agents differ only in how they stray. This change favours the learning-driven agent. A dial for how long a kind of task stays (1 to 3 eras) was added.

## World
Every seed is a different world; nine dials are drawn fresh. No single hand-picked world decides.
Budget range: every rung of the ladder where (a) staying home and random straying solve 20-80% and (b) straying with perfect foresight, with the same everyday work, beats both by at least 10 points. 20-80 fails (floor). 40-160 passes (61 against 45 and 42). 75-300 passes (84 against 71 and 69). 150-600 fails (room 8). So: 40 to 300 units per era. Seeds 1000-1063.

## Rivals, strong on purpose
- Random straying may skip what it masters and may stick to recent skills; practice seeds decide. The strong version decides the verdict. Plain random straying is reported beside it.
- The planner forecasts needs from past needs and from what builds on them, knows the prerequisites of needed skills, and strays at random when nothing is worth planning.
- Same everyday-work settings for all, tuned on staying home. 60 settings per rival, 120 for the learning-driven agent. It may use any of three measures of learning progress, the paper's own (3.6) among them.

## Reported, no verdict
Staying home; least-tried-first (`count`); `ideal`, which sees its true learning progress (if even that fails, the principle fails and not the measurement); foresight; results along each dial; score against share of budget strayed; task kinds ever solved. If `count` ties with a passing learning-driven agent, the report must say so.

## Tier
OE-1 only: the agent chooses what to practise. The world names the skills and sets the tasks. The test cannot show an agent inventing tools (OE-2) or tasks (OE-3).
