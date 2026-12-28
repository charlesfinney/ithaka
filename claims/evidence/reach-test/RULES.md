# Maze test 4: pass rules, written before any checked agent ran (2026-12-28)

World chosen by SELECTION.md: 5,000 units (room to win 13.7 +- 2.2 points, planning 16.7 +- 1.6; 99% intervals). 7,000 units missed the bar, lower end 9.4.
Measure: share of 120 fresh final tasks per seed solved at depth 6 to 8. 200 fresh seeds (6000 to 6199), one run, 99% t intervals of same-seed differences.
Tuning: 24 settings per agent, practice seeds 0 to 79. For the checked agent, what it does at a gap (stop, or fill with its estimates) is one of the tuned choices.

| Rule | Passes only if |
|---|---|
| P1 Reach | the checked agent beats ALL THREE: every tool that ever worked, the frequency library, plain success rates |
| P2 Slower decay | its log-accuracy falls more slowly with depth (1 to 8) than that of all tools; 99% bootstrap interval over seeds |
| H1 | holds in this world only if P1 and P2 both pass |
| P3 The certificate earns the credit | the checked agent beats BOTH: its own trials planned by plain rates, and the tuned bench agent that has test trials but no certificate |
| Strict reading | the same as P1 for the agent that uses certified tools only and stops at a gap (paper 6.2, item 9) |

If P1 passes and P3 fails: dedicated testing pays, the certificate does not. The paper must say so.
If P1 fails: H1 fails in a world with room to win, and the room-to-win excuse is gone.

A prediction from theory: for independent operators, the chance that a plan works is the product of expected rates. An agent with well-calibrated rates and the same data therefore cannot lose to a pass/fail label on average. So P3 should fail, and any win under P1 should come from the extra trials.

Secondary, no verdict: other budgets (30,000, 14,000, 7,000), 4 weak keys per door, every failure fatal, trivia colours; success by depth; losses split into errors and gaps; error per operator; rescue rate; gap rule off; one step at a time; best bookkeeping (knows how the world draws its rates).
