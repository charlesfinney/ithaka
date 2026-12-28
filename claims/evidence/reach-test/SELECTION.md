# Maze test 4: how the world gets chosen

Written 2026-12-28, before any agent ran. The aim is a world that gives checks room to win without choosing one where they do win.

1. The world comes from maze test 3 without its trivia: a line of locked rooms, single-use keys, no spare keys in final tasks, half the rules change halfway. Practice stops at depth 3; scoring uses depth 6 to 8.
2. One dial moves: the training budget. Ladder: 30,000, 20,000, 14,000, 10,000, 7,000, 5,000 units.
   Reason: the paper (Section 6.4, written before this test) expects checks to pay "where trials are scarce, where many weak candidates make a lucky one look good, and where a mistake cannot be undone".
3. At each rung the plain success-rate agent is tuned first (24 settings, practice seeds 0 to 79). A badly tuned rival would fake room to win.
4. Entry checks, on fresh practice seeds 100 to 199 at depth 6 to 8:
   a. true rates beat the tuned success-rate agent by at least 10 points (paper 6.2, item 10);
   b. with true rates, planning beats one step at a time by at least 10 points.
   Both 99% intervals must lie above 10.
5. The main world is the LARGEST budget that passes both. No checked agent runs before this choice is made.
6. If no rung passes, the ladder repeats with 4 weak keys per door colour instead of 2. If that fails too, the finding is: no reasonable world of this family leaves room, and no scored run follows.
7. The other rungs and the variant worlds still run in the scored test and get reported, so that the reader sees where checks win and where they lose.
