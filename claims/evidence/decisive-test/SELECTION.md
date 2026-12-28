# Maze test 5, the decisive test of checked tools: how the worlds get chosen

Written 2026-12-28, before any agent ran in this code.

Two cases where checks could still earn their place, both from Charles's decision card:
- **Cheap**: the main world of maze test 4 (5,000 units), but a trial costs 5 units, under a third of an average cupboard stray (17). Taken over unchanged; its room to win was measured there (14.2 +- 0.8).
- **Context**: every door shows one of 4 situations. Half of the good tools fail in exactly one situation. Practice shows the situations in shares of 40, 30, 20 and 10%; final tasks show them equally often, so an average hides the fault. A trial costs the normal 17 units and may be set up in any situation.
- **Both**: the context world with trials at 5 units. The best case for checks.

Budget of the context world: ladder 40,000, 28,000, 20,000, 14,000, 10,000, 7,000, 5,000 units. At each rung the two agents that never run trials get tuned first (plain success rates; success rates kept per situation). Entry checks on practice seeds 100 to 199, depth 6 to 8, 99% intervals:
a. true rates beat the better of the two by more than 10 points;
b. with true rates, planning beats one step at a time by more than 10 points;
c. the budget can pay for the checks: 3 trials of each needed tool in each situation at 17 units cost at most half of it.
The largest budget that passes a and b is used. If it fails c, the test still runs there, and the README says so. No agent that runs trials acts before this choice.
