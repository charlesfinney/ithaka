# Ithaka pilot: budgeted straying in a shifting maze

A small, deliberately honest toy study. Everything is in `ithaka_maze.py` (one file, Python + numpy + matplotlib). The file's docstring explains each design choice.

```
python ithaka_maze.py            # full run: 20 seeds, 2 conditions, 4 agents + 11 sweep/ablation configs (600 runs, ~85 s on 4 cores)
python ithaka_maze.py --quick    # 4 seeds, T=100 (~12 s)
```

Files: `results.json` holds all parameters, summary statistics (mean, 95% t-CI) for every configuration, the probe and the paired comparisons. `summary_table.csv` is the same summary as a flat table. `per_seed_metrics.csv` has one row per run. `paired_vs_planetes.csv` has same-seed differences. `curves_heatmaps.json` holds the raw curves behind the figures. `fig1`–`fig4` are the PNG figures.

## What was run

**Maze.** 15×15. Start S=(7,1), goal G=(1,13).
- Route A (the "home river"): up and along the top, 18 steps.
- Route B (the side region): down into a 4×13 room, across it, then up the right column, 24 steps.
- Dead ends: an alcove next to S (the noisy-TV site) and two short stubs.
- At episode 150 of 300, cell (1,12) becomes a wall. Route A then dead-ends one step before G, and route B is the only way through.
- Reward is +1 at G. γ=0.97, episodes are capped at H=150 steps. Episode performance = 1 − steps/H, or 0 if G is not reached.
- Condition **tv**: standing on the alcove end shows a random symbol out of 16 each step. Condition **clean**: same geometry, no flicker.

**Budget.** One unit = one model evaluation: either a real step or one Dyna planning lookup. Every agent does 10 lookups per step, so each step costs 11 units. Every agent has the same allowance (T·H·11) and uses the same seeds 0–19.

**Diffusivity.** For each (state, action) pair, each prediction is scored before its outcome is revealed: the held-out residual e = 1 − p̂(observed outcome), from a Laplace-smoothed categorical predictor. D is the split-conformal (α=0.2) quantile of the last 6 residuals. A pair is uncertified (D=1) until it has been visited 7 times. Deterministic pairs then settle at D≈0.02–0.1. Noisy-TV pairs stay at D≈0.95.

**Agents** (all Dyna-Q, learning rate 0.5):
1. `greedy`: ε=0.01.
2. `egreedy`: ε=0.1.
3. `curiosity`: acts on Q_ext + β·Q_int, where Q_int is learned from the prediction error e. β=0.05 was fixed in advance. No budget, gate or patience.
4. `planetes`:
   - **Nostos** (home) is exactly `greedy`.
   - A **stray** follows Q_int, which is learned from **learning progress**: LP = drop in mean held-out error between the older and the recent 3-sample windows.
   - A stray launches when max Q_int > θ=0.1, the next pair is not overloaded, and the stray account can pay for a full patience-length stray.
   - **Patience**: γ_p=0.95, so a stray lasts at most 20 steps.
   - **Stray account**: income is 15% of an episode's allowance, capped at 3 episodes' worth.
   - **Overload gate**: abort when the next pair is *certified* with D>0.8, when the next step would overdraw the account, or when Q_int ≤ θ.
   - Curiosity and Planetes share the same optimistic Q_int initialisation (1.0) and the same γ_int.

**Interpretive choice (flagged).** By definition an uncertified pair has maximal width. A gate on raw D would therefore stop Planetes from ever entering new cells. So the gate keys on *measured* (certified) extreme width. "Moderate" diffusivity then means: not certified-extreme, and LP>0.

**Trust tiers and the probe.**
- Operators are loop-erased trajectory segments between 12 hand-placed waypoints, up to 3 per ordered pair.
- **tag** = seen in a trajectory.
- **certificate** = 30 independent executions in the current world (10% random-action slip, closed-loop executor) give a Beta posterior 5% quantile > 0.9, which in practice means 30/30.
- **native** = certified at the end of both phases.
- Probe tasks run in the post-shift world:
  - **depth** d = 1–8 legs: visit waypoints in a new order starting from S. One S→G run needs 3 legs.
  - **width** w = 1–5: visit w waypoints in any order and then reach G. The composer chooses among w! orders.
- Four planners:
  - `certified`: compose only certificate/native operators.
  - `all`: compose every fragment, shortest first.
  - `model`: no operators; BFS replanning on the agent's own tabular model, which it repairs online.
  - `oracle`: the same replanner with the true map.

**Recovery.** The number of post-shift episodes until the trailing 5-episode mean reaches 90% of the post-shift optimum (1−24/150). We also report 90% of the agent's own pre-shift level. Runs that never get there are censored at 150, so the means of censored metrics are lower bounds.

## Results (20 seeds, mean ± 95% CI)

### Main table

| cond | agent | pre-shift cum. perf | pre perf (last 20 eps) | pre-shift units | pre-shift stray units* | eps to recover (90% opt, censored at 150) | frac. recovered | units to recover | post-shift cum. perf | TV share pre / post |
|---|---|---|---|---|---|---|---|---|---|---|
| clean | greedy | 95.3 ± 15 | 0.853 ± 0.044 | 90.2k ± 25k | 188 ± 37 | 129 ± 24 | 0.15 | 211k ± 41k | 18.4 ± 21 | 0.033 / 0.012 |
| clean | egreedy | 94.0 ± 15 | 0.841 ± 0.044 | 92.4k ± 25k | 1.97k ± 340 | 103 ± 27 | 0.50 | 166k ± 46k | 41.0 ± 23 | 0.032 / 0.012 |
| clean | curiosity | 20.2 ± 8 | 0.364 ± 0.16 | 214k ± 13k | 45.3k ± 21k | 120 ± 22 | 0.50 | 190k ± 37k | 17.5 ± 12 | 0.010 / 0.002 |
| clean | **planetes** | 93.4 ± 3.1 | 0.764 ± 0.026 | 93.4k ± 5k | 16.4k ± 2.7k | **71.5 ± 33** | **0.65** | **111k ± 56k** | **61.6 ± 25** | 0.009 / 0.009 |
| tv | greedy | 80.3 ± 18 | 0.801 ± 0.11 | 115k ± 29k | 124 ± 34 | 150 ± 0 | 0.00 | 248k (all) | 0 ± 0 | 0.046 / 0.020 |
| tv | egreedy | 79.1 ± 17 | 0.790 ± 0.11 | 117k ± 29k | 1.51k ± 340 | 143 ± 9 | 0.20 | 233k ± 17k | 7.3 ± 8.5 | 0.045 / 0.018 |
| tv | curiosity | **0 ± 0** | 0 | 248k (all) | 0** | 150 ± 0 | 0.00 | 248k (all) | 0 ± 0 | **0.94 / 0.98** |
| tv | **planetes** | 92.5 ± 3.0 | 0.710 ± 0.041 | 94.9k ± 5k | 20.7k ± 2.9k | **107 ± 29** | **0.35** | 171k ± 52k | **34.2 ± 23** | **0.007 / 0.011** |

\* Stray units use one definition for every agent: a step whose action was not in the argmax set of Q_ext. ** If Q_ext is flat (the goal was never found), no step counts as a stray under that definition. Trapped curiosity therefore shows 0 stray units while spending 94% of its steps on the TV. The metric is blind in that case.

The other recovery reference (90% of the agent's *own* pre-shift level) is in `summary_table.csv`. Clean: greedy 129, egreedy 103, curiosity 106, planetes 71 episodes. That reference is degenerate for agents with a poor pre-shift level: tv-curiosity "recovers" in 5 episodes from a baseline of 0.

**Paired same-seed differences, Planetes minus baseline** (`paired_vs_planetes.csv`):

| cond | metric | vs greedy | vs egreedy | vs curiosity |
|---|---|---|---|---|
| clean | eps to recover (lower = better) | −57 ± 44 (Planetes faster in 13 of 20 seeds, slower in 2, 5 tied) | −31 ± 44 (13 / 4 / 3); CI includes 0 | −48 ± 42 (11 / 6 / 3) |
| clean | post-shift cum. perf | +43 ± 36 | +21 ± 36; CI includes 0 | +44 ± 27 |
| clean | pre-shift cum. perf | −1.9 ± 15 (n.s.) | −0.6 ± 15 (n.s.) | +73 ± 8 |
| clean | pre perf, last 20 eps | **−0.088 ± 0.05** (Planetes lower in 18 of 20) | −0.077 ± 0.05 | +0.40 ± 0.16 |
| tv | eps to recover | −43 ± 29 (Planetes faster in 7, 13 tied/both censored) | −36 ± 29 | −43 ± 29 |
| tv | post-shift cum. perf | +34 ± 23 | +27 ± 24 | +34 ± 23 |

### Trust tiers (fragment counts per run, clean)

greedy 37 tags / 29 certified / 13 native; egreedy 42 / 33 / 13; curiosity 40 / 32 / 17; planetes 50 / 40 / 20. Every agent holds about 0.7–0.95 stale fragments through the blocked cell; none of them ever certifies in phase 2. Certification used 17k–28k extra env steps per run, counted as probe overhead, not training budget.

### Compositional probe (clean, success rate)

| agent | planner | d=1 | d=3 | d=5 | d=8 | w=1 | w=3 | w=5 |
|---|---|---|---|---|---|---|---|---|
| any | oracle (true map) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| greedy | certified / all / model | .66 / .73 / .74 | .28 / .35 / .38 | .13 / .20 / .22 | .02 / .07 / .09 | .04 / .09 / .10 | .04 / .05 / .06 | .03 / .03 / .02 |
| egreedy | certified / all / model | .75 / .80 / .85 | .33 / .43 / .53 | .17 / .21 / .34 | .09 / .12 / .20 | .34 / .19 / .45 | .23 / .20 / .34 | .18 / .18 / .28 |
| curiosity | certified / all / model | .88 / .85 / .93 | .34 / .42 / .62 | .14 / .17 / .43 | .05 / .09 / .30 | .51 / .28 / .80 | .43 / .35 / .67 | .32 / .33 / .57 |
| planetes | certified / all / model | .76 / .83 / .87 | .40 / .52 / .57 | .25 / .30 / .36 | .15 / .19 / .25 | .39 / .39 / .58 | .30 / .42 / .51 | .21 / .40 / .46 |

CIs are about ±0.05–0.2 (see `results.json`). The tv-condition numbers are in the same file. There, trapped curiosity scores ≈0 beyond d=1.

### Parameter sweeps and ablations (all reported, none selected)

All primary parameters were fixed before the first full run. Two implementation fixes were made after a 4-seed smoke test, before any full run:
- Predictor pseudo-count 0.01 → 0.001. With 0.01, the decaying error of deterministic cells built self-loops in Q_int that were worth more than the optimistic initialisation, and curiosity froze.
- Certification count 4 → 7. With 4, the conformal window still contained the first, uninformed residual, so every briefly visited cell read as "certified-extreme".

| config (20 seeds) | clean: recover eps / post cum. perf / pre cum. perf | tv: recover eps / TV share pre |
|---|---|---|
| curiosity β=0.01 / 0.05 / 0.2 | 126 / 21 / 38 · 120 / 18 / 20 · 134 / 13 / 11 | 150 / 0.94 for **all three β** |
| planetes θ=0.05 / 0.1 / 0.3 | identical (71.5 / 62 / 93) | identical (107 / 0.007) |
| planetes κ=0.05 / 0.15 / 0.3 | 114 / 32 / 99 · 71.5 / 62 / 93 · 150 / 34 / 75 | 124 / 0.023 · 107 / 0.007 · 150 / 0.004 |
| planetes γ_p=0.95 / 0.97 / 0.98 *(post-hoc)* | 71.5 / 62 / 93 · 109 / 42 / 94 · 107 / 48 / 87 | 107 · 104 · 107 |
| planetes, overload gate off *(post-hoc)* | 71.7 / 62 / 93 | 97 / 0.009 |
| planetes, error signal instead of LP, gate on *(post-hoc)* | 70.7 / 59 / 102 | 150 / **0.385** |
| planetes, error signal, gate off *(post-hoc)* | 68.3 / 59 / 102 | 150 / **0.315** |

## Honest interpretation

1. **The bet-hedging story holds in this maze, with large variance.** Planetes paid for straying in late pre-shift performance: 0.76 vs 0.85 for greedy, worse in 18 of 20 seeds. That is the "looks wasteful" frame. Its cumulative pre-shift performance was nonetheless indistinguishable from greedy's, because greedy spends its early episodes random-walking. After the shift Planetes recovered faster than greedy (−57 ± 44 episodes, paired) and had more post-shift reward. Against ε-greedy the advantage has CIs that include zero. Fig. 2 shows the mechanism: Planetes' pre-shift strays cover the room and the lower right column, while greedy's barely leave route A.
2. **Plain curiosity is wasteful even without a trap.** In the clean maze it spent twice the units of every other agent before the shift and still earned the least pre-shift reward.
3. **The noisy TV traps plain curiosity completely:** 94–98% of steps at every β tried. Before the goal is ever found Q_ext ≡ 0, so β cannot matter; the trap is set before extrinsic value exists. Budgeted Planetes spent 0.7% of its steps on the TV, less than greedy (4.6%, from random walking).
4. **The ablation says learning progress, not the overload gate, avoids the TV.** With the gate off, Planetes still avoids it (0.9%). With LP replaced by raw error, it is trapped about 30–40% of the time *with or without* the gate. With the gate on, it does worse: it hovers at the alcove entrance, aborting and relaunching. In the clean maze the gate never fired meaningfully. As implemented, the overload gate is not doing useful work in this pilot.
5. **Some knobs are inert, and one result went against my expectation.**
   - θ is inert: optimistic untried pairs keep Q_int above any θ tested, so strays always run until patience ends them (338 patience aborts, ≈0 LP aborts).
   - κ shows a real trade-off: 0.3 overspends and never recovers.
   - Longer patience (post-hoc, tried because 20 steps cannot reach the top of the right column from S) made recovery *worse*, not better (109 vs 71.5 episodes). I did not chase this.
6. **The compositional probe mostly measures coverage, and tabular planning beats operators everywhere.**
   - The oracle replanner scores 1.00 at every depth and width. All failures come from gaps in the agents' knowledge, not from task difficulty.
   - Each agent's own BFS model planner beats both operator composers at every depth and width. In this setting the operator layer adds nothing over planning on a tabular model.
   - Certified-only vs all fragments is mixed. At depth, "all" ≥ "certified" for every agent: certification removes coverage. On width tasks (all of which end at G, through the changed region), certified beats all for curiosity (.51 vs .28 at w=1) and ε-greedy (.34 vs .19), because "all" picks the shorter, stale route-A fragment. For Planetes, all ≥ certified.
   - "Higher depth than seen" is only partly held out. Every exploring agent's training episodes chained about 10–11 waypoint legs, so what is new in the test is the *order*, not the length. Success falls with depth mostly because per-leg failures (coverage gaps, 10% slips) compound.

## What this does NOT show

- **Toy, tabular, deterministic world.** 89 cells, a fully observed position and a hand-built shift. Nothing here bears on function approximation, partial observability or realistic compute budgets.
- **The maze was designed for this story.** We asked for a world where exploitation gets stuck and earlier straying into the side region pays off. A different geometry, for example with route B beyond the patience radius, would change the ranking.
- **The overload gate's value is not demonstrated.** In this pilot the TV is avoided by the LP signal alone.
- **Hand-designed operators.** Waypoints are placed by hand and fragments are loop-erased trajectory segments. The probe does not show that the agents *discover* useful abstractions. Tabular BFS solves everything the operators solve, and more.
- **The certification threshold is coarse.** With 30 trials, LB > 0.9 effectively means 30/30. The trials run in the true world, at a cost of about 20k steps, which is not counted in the training budget.
- **Recovery metrics are censored.** Many runs never recover within 150 episodes, so the means are lower bounds. Stale Q values decay slowly here (no step penalty, so no optimism).
- **The budget does not bind the baselines.** Every agent has the same allowance and only Planetes is limited by its own account. A hard shared cap would have penalised curiosity more.
- **Single implementation, n = 20 seeds.** Several CIs are wide. Some differences (for example Planetes vs ε-greedy) are not significant.
