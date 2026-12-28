# Maze test 5: pass rules

Written 2026-12-28, before any tuning of agents that run trials. Worlds: SELECTION.md.
Measure: share of 120 fresh final tasks per seed solved at depth 6 to 8. 800 fresh seeds (7000 to 7799), one run, no early stop. Same-seed differences. Three worlds mean three chances, so every rule uses 99.67% t intervals (1% shared by three).
Tuning: 96 settings for every family, practice seeds 0 to 79. No head start for anyone this time.

Agents: `plain` (success rates, no trials), `ctx` (success rates per situation, no trials), `bench` (trials, no pass/fail label), `checked` (trials and certificates), `checked_rates` (the trials of `checked`, planned by its plain rates).
The testing system is `bench` or `checked`, whichever scores higher on the practice seeds. That choice is frozen before the run.

| Rule | Passes in a world only if |
|---|---|
| R1 Testing pays | the testing system beats `plain`, and `ctx` where situations matter |
| R2 The certificate adds something | `checked` beats `plain`, and it beats BOTH `bench` and `checked_rates` by at least 1 point (lower end of the interval above 1) |

Why 1 point in R2: with 800 seeds the comparison with `checked_rates` can see 0.2 points. A gain that small does not pay for a certificate layer.

Verdicts, fixed now
- Narrowed H1 (paper 3.5) holds in this toy world if R1 passes in `cheap`. If not, it is refuted here.
- The certificate has earned a place in the maze design if R2 passes in at least one of the three worlds. If R2 fails in all three, it has not, and the project has no evidence left for it.
- R1 passes and R2 fails: test the tools, count the results, drop the label.

Expectation from theory: a planner that multiplies calibrated rates already uses all the information a pass/fail label carries. The label can only help by steering trials to better places. So R1 should pass and R2 should fail.
