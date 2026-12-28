# Maze test 5: world choice and pass rules

Written 2026-12-28, before any learning-driven or planning agent ran. Only `none`, plain random straying and the oracle had run (seeds 0-99 and 1000-1079).

## Why this world
Test 3 built one sudden change into one world; repeating it would prove little. Here every seed is a different world. Eight dials (how far the future resembles the past, noise, trivia, budget, delay before a skill is needed, prerequisites, curve shape, reach) are drawn fresh per seed. No single hand-picked world decides.

## How the budget range was chosen
Ladder: 40-160, 75-300, 150-600, 300-1200, 600-2400 units per era. Rule: the SMALLEST range where staying home and the better plain random agent both solve 20-60% and the oracle leads both by at least 10 points. 40-160 fails (random 14%). 75-300 passes (home 39%, random 30%, oracle 91%).
A first version, where a missing prerequisite always blocked all progress, was dropped: home and random both solved 0%. The dial `lock` replaced it.

## Pass rules
Measure: share of arriving tasks solved, eras 31-60. Agents compared on the same worlds. 99% t intervals.
| Rule | Learning-driven straying passes only if |
|---|---|
| D1 | it beats random straying, whole interval above 5 points |
| D2 | it beats planning for expected needs, whole interval above 5 points |
| D3 | it still leads both in the last quarter (eras 46-60), whole intervals above 0 |
PASS = D1, D2 and D3. Anything else = FAIL.

Why 5 points: test 3's lead was 2.5 and convinced nobody, so "clearly" means at least twice that. It is half of the 10-point room that the paper demands (6.2, item 10).

## The rivals are strong on purpose
- Random straying may ignore what it already masters and may stick to recent skills. Practice seeds decide whether it does. Plain random straying, without either, is reported beside it. The strong one decides.
- The planner knows the prerequisites of needed skills, forecasts from past needs and from what builds on them, and strays at random when nothing is worth planning. It may weigh needs by learning progress.
- Every family gets 60 settings, the same practice seeds and the same budget. The learning-driven agent may use any of three measures of learning progress, the paper's own among them.

## Reported, no verdict
Least-tried-first straying (`count`), staying home, oracle; results along each dial; number of task kinds ever solved; score against share of budget strayed. If `count` ties with a passing learning-driven agent, the report must say that learning progress did not earn the credit.

## Tier
OE-1 only: the agent chooses what to practise. The world names the skills and sets the tasks. The test cannot show an agent inventing tools (OE-2) or tasks (OE-3).
