# Maze test 5, the deciding test: world choice and pass rules (version 3)

Written 2026-12-28, before the learning-driven agent or the planner was scored on the measure below.

## Pass rules, unchanged from version 1
Measure: share of brand-new kinds of tasks solved at the moment they arrive, eras 31-60. On arrival no reaction is possible, so only earlier straying can help. Agents compared on the same worlds. 99% t intervals.
| Rule | Learning-driven straying passes only if |
|---|---|
| D1 | it beats random straying, whole interval above 5 points |
| D2 | it beats planning for expected needs, whole interval above 5 points |
| D3 | it still leads both in the last quarter (eras 46-60), whole intervals above 0 |
PASS = D1, D2 and D3. Anything else = FAIL.
Why 5 points: test 3's lead was 2.5 and settled nothing, so "clearly" means at least twice that. It is half of the 10-point room that the paper demands (6.2, item 10).

## What changed on the way here, and what was known
All of this happened on practice seeds. The pass rules D1-D3 and the 5 points never changed.
1. Version 1 (folder v1): learning-driven 38%, random 43%, planner 76%. Unfair: only the planner knew what the current tasks needed, so it did its everyday work better. Fixed: every agent now does the same everyday work with the same knowledge and differs only in how it strays. A dial for how long a kind of task stays (1 to 3 eras) was added.
2. Version 2 (folder v2) scored all current tasks over the whole era: learning-driven 52.9%, random 53.0%, planner 56.0%, perfect foresight 60.6%. Everyday work repaired most gaps within the era, so even perfect foresight led by only 7.6 points. No agent could have passed. A test nobody can pass decides nothing.
3. Version 3 (this one) keeps the world and scores new kinds on arrival. Chosen only on staying home, random straying and foresight: room 20.3 points at 40-160 units and 15.8 at 75-300 (seeds 1100-1139).
Both fixes help the learning-driven agent or are neutral to it. Neither was chosen by looking at its new score. The whole-era score is still reported.

## World
Every seed is a different world; nine dials are drawn fresh. No single hand-picked world decides.
Budget range 40 to 300 units per era: the two rungs of the ladder with at least 10 points of room on arrival. At 150-600 and 300-1200 the room is 3.9 and 2.5 points, because everyone can afford to learn everything.

## Rivals, strong on purpose
- Random straying may skip what it masters and may stick to recent skills; practice seeds decide. The strong version decides the verdict. Plain random straying is reported beside it.
- The planner forecasts needs from past needs and from what builds on them, knows the prerequisites of needed skills, and strays at random when nothing is worth planning.
- Same everyday-work settings for all, tuned on staying home. 60 settings per rival, 120 for the learning-driven agent. It may use any of three measures of learning progress, the paper's own (3.6) among them.

## Reported, no verdict
Staying home; least-tried-first (`count`); `ideal`, which sees its true learning progress (if even that fails, the principle fails and not the measurement); foresight; results along each dial; score against share of budget strayed; task kinds ever solved. If `count` ties with a passing learning-driven agent, the report must say so.

## Tier
OE-1 only: the agent chooses what to practise. The world names the skills and sets the tasks. The test cannot show an agent inventing tools (OE-2) or tasks (OE-3).
