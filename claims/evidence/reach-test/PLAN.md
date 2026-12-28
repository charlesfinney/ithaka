# Maze test 4: do checked tools reach deeper than unchecked ones? (H1)

Fixed on 2026-12-28, after the rehearsal and before the scored run. Not registered publicly; HASHES.txt fixes every file and its hash was posted in the project thread before the run. SELECTION.md (how the world gets chosen) and RULES.md (pass rules) were written earlier, before any checked agent ran; this file repeats the rules and lists every change.

## Scored run
Main world: 5,000 units of training compute. 800 fresh seeds (6000 to 6799), once, no early stop. Measure: share of 120 fresh tasks per seed solved at depth 6 to 8. 99% t intervals of same-seed differences.

| Rule | Passes only if, in the main world |
|---|---|
| P1 Reach | `checked` beats ALL THREE: `all` (every tool that ever worked), `library` (most used tools), `rates` (plain success rates) |
| P2 Slower decay | its log success falls more slowly with depth 1 to 8 than that of `all`; 99% bootstrap interval |
| H1 | holds in this world only if P1 and P2 both pass |
| P3 The certificate earns the credit | `checked` beats BOTH: its own trials planned by plain rates, and `bench` (test trials, no certificate) |

The same rules are read for `first` (certified tools first, estimates only where a gap would stop the plan) and `strict` (certified tools only, stops at a gap; the wording of paper 6.2, item 9). `checked` gives the headline because it is the strongest version.
A pass with a lead under 2 points over `rates` gets reported as small.
P1 passes, P3 fails: dedicated testing pays, the certificate does not. P1 fails: H1 fails in a world with room to win.

## Changes to RULES.md, all before the scored run
1. Seeds: 800 instead of 200. The rehearsal gave +-2.3 points with 100 seeds, too wide to tell a small lead from none.
2. The checked agent may choose among 648 settings, not 24; its rivals have 24 to 48. This favours the checked agent on purpose.
3. `all` and `library` may also fill gaps with estimates. Without that they lost mostly to gaps, not to bad tools, and beating them proved little (library 37% without, 70% with).
4. World `fatal` dropped: with no spare keys every failure is already fatal in final tasks. New worlds: `spare` (one spare key per room, so recovery is possible) and `cheap` (a trial costs 5 units, not 17).
5. Added diagnosis `tried`: the agent knows the true rate of every tool it has tried. Its lead over `rates` is the most that any check of known tools could win.

## What practice already showed
Selection seeds: 7,000 units missed the entry bar (11.4 +- 2.1), 5,000 passed (13.7 +- 2.2); planning beats one step at a time by 16.7 +- 1.6. Perfect checks of tried tools would win about 12 of those points, so the prize is real.
Rehearsal (seeds 200 to 299): `checked` beats `all` by 10 points and roughly ties `library` (+2.0 +- 2.5) and `rates` (+0.9 +- 2.3). P1 will probably fail or pass by a hair; P2 should pass; P3 should fail; `strict` fails badly. In `cheap` and `spare` the checked agent led `rates` clearly.

## Secondary, no verdict
Budgets 7,000, 14,000, 30,000; 4 weak keys per door; trivia colours; `spare`; `cheap`. Success by depth, losses to errors and gaps, error per operator, rescue rate, gap rule off, one step at a time, other bookkeeping (`flat` = the formula of maze test 2, `raw` = wins over tries, `informed` = knows how the world draws its rates).

## Known limits before the run
Final tasks in the main world allow no recovery, so the recovery half of H1 is tested only in `spare`, where planning matters little. The cut of a task into operators is given by hand. One author wrote the world, the agents and the rivals.
