# Maze test 3: expected reuse against learning progress (2026-12-28)

Result: all three rules failed. Ranking strays by expected reuse gained nothing over learning progress alone.
Rules: PLAN.md, written before the scored run, not registered publicly. 200 fresh seeds (5000 to 5199), run once. 99% intervals, same-seed differences, share of tasks solved at depth 6 to 8.

| Rule | Comparison | Points | Verdict |
|---|---|---|---|
| R1 | reuse minus learning progress | +0.1 +- 1.2 | Failed |
| R1 | reuse minus learning progress per cost | -0.1 +- 1.1 | Failed |
| R2 | reuse minus blueprint count | -2.1 +- 1.0 | Failed |
| R2 | reuse minus past-use count | +0.4 +- 1.2 | Failed |
| R3 | no warning: reuse with free share minus learning progress | -14.7 +- 2.0 | Failed (limit -4) |

| Agent | Main | No warning | No trivia |
|---|---|---|---|
| No strays | 40.4 | 40.4 | 40.4 |
| Random | 79.2 | 78.5 | 84.5 |
| Learning progress | 81.7 | 81.5 | 86.0 |
| Learning progress per cost | 81.9 | 81.2 | 85.9 |
| Blueprint count | 83.9 | 39.6 | 85.1 |
| Past-use count | 81.4 | 79.9 | 84.1 |
| Reuse | 81.8 | 40.2 | 82.4 |
| Reuse plus free share | 82.0 | 66.8 | 84.2 |
| Perfect forecast | 86.5 | 86.3 | 86.7 |

Room to win existed: the perfect forecast beat learning progress by 4.8 +- 1.1 points.
Secondary, no verdict: blueprint count beat learning progress by 2.2 +- 1.2. The forecast's rank correlation with later use was 0.31 (main) and -0.01 (no warning). It cost 5,079 of 30,000 units. Free planning did not rescue it: +0.8 +- 1.3 over learning progress. Reuse spent nothing on dull or noisy cupboards; learning progress spent 65% of its stray budget there. With certified operators only, all scores are low, and reuse leads learning progress (13.6 against 2.8), but without trivia the order reverses (15.0 against 29.2). That comparison had no rule.

Limits: one toy world written by Claude; the author knew the rehearsal results, which already pointed to failure; the forecast is one simple version (plans through 20 sampled blueprints); the adaptation probe for fractured networks was not run.

Rerun: python3 tune.py; python3 run.py 5000 5199 OUT; python3 analyze.py OUT. Files are fixed in HASHES.txt.
