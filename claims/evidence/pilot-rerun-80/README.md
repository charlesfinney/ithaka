# Maze rerun on 80 new seeds (2026-12-23)

Same code and parameters as `../pilot/`, seeds 1000 to 1079. `PLAN.md` was written before the run. One run, not pooled with the pilot.

**Main test: passed.** In the clean maze, Planetes recovered 46 ± 18 episodes faster than ε-greedy (95% interval of the paired difference; faster in 39 seeds, slower in 13, tied in 28).

| Clean maze, Planetes against | Episodes to recover | Post-shift reward | Late performance before the shift |
|---|---|---|---|
| ε-greedy | -46.0 ± 17.8 | +34.8 ± 14.2 | -0.054 ± 0.058 |
| Greedy | -52.0 ± 17.9 | +40.4 ± 14.3 | -0.064 ± 0.058 |
| Curiosity | -35.8 ± 17.1 | +27.8 ± 13.6 | +0.298 ± 0.077 |

Noisy-TV maze: 28.0 ± 15.9 episodes faster than ε-greedy; late performance before the shift 0.154 ± 0.032 lower.

Against us:
- Curiosity recovered in a larger share of clean runs (0.64 against 0.55), though later and with less reward.
- The agent's own map plus search beat both operator composers at every depth.
- The overload-gate ablation was not rerun. That finding still rests on the 20-seed pilot.
- Same maze the design was built around. The plan was not registered publicly.

Files: `run.py` (runner), `results.json`, `per_seed_metrics.csv`, `summary_table.csv`, `paired_vs_planetes.csv`.
