# Rerun plan, written before the run (2026-12-23)

- Code: `../pilot/ithaka_maze.py`, unchanged. All parameters unchanged.
- Seeds: 1000 to 1079 (80 new seeds; the pilot used 0 to 19). One run, no stopping early, no second try.
- Main question: does Planetes recover faster than ε-greedy in the clean maze (`rec_eps_opt`, paired by seed)?
- Decision: supported only if the 95% confidence interval of the mean paired difference excludes 0 in Planetes' favour.
- Everything else is secondary: post-shift reward, the noisy-TV maze, the comparison with greedy.
- The new seeds stand alone. We do not pool them with the pilot.
