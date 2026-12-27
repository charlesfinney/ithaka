# Maze test 2: the overload gate and the operators (2026-12-27)

`PLAN.md` was written before the scored run. 200 fresh seeds per test, one run. Pass marks use 99% intervals of same-seed differences; other intervals are 95%. Not registered publicly.

**The gate now does real work, but a fuel light does it slightly better. Trust in operators now helps, but plain success rates beat certificates. The familiarity penalty does nothing measurable.**

## Verdicts
| Test | Result | Verdict |
|---|---|---|
| G1 Gate against no gate | Reward +48.0 ± 6.0; collapses 14.2 ± 1.7 fewer (16 against 30 in 300 days) | **Pass** |
| G2 Gate against a fuel light | Reward -5.7 ± 2.3 | **Fail**, the fuel light wins |
| S1 Gated Planetes against greedy | Reward -19.1 ± 2.8 | **Fail**, staying home wins |
| O1 Certified against all operators, depth 6 to 8 | Success +0.148 ± 0.026; slower decay with depth | **Pass** |
| O1 Certified against the frequency library | +0.079 ± 0.025 | **Pass** |
| O2 Certified against plain success-rate estimates | -0.096 ± 0.018 | **Fail**, estimates win |
| O2 Certified against one step at a time | -0.099 ± 0.022 | **Fail**, no composition wins |
| O2 Certified against own map plus search | +0.487 ± 0.040, but see the first defect below | Not a fair win |
| C Familiarity penalty against plain Planetes | -0.011 ± 0.037 | **Fail**, no effect seen |
| C Familiarity penalty against a count bonus | -0.017 ± 0.037 | **Fail**, no effect seen |

## Test 1, the gate
Each seed draws a new maze. One energy reserve pays for every step. Marsh steps sometimes cost 30 instead of 1. An empty reserve ends the day and costs three more days. The gate compares conformal upper bounds (next step, whole stray, trip home) with the reserve. The fuel light forbids straying below 90% of a full reserve.

| Reward over 300 days | Calm | Mild | Main test | Severe | Pilot maze plus marsh |
|---|---|---|---|---|---|
| Greedy, never strays | 206 | 204 | 201 | 173 | 182 |
| Planetes, no gate | 182 | 172 | 134 | 81 | 118 |
| Planetes, averages instead of bounds | 182 | 172 | 136 | 86 | 119 |
| Planetes, fuel light | 182 | 185 | 187 | 163 | 169 |
| Planetes, Ithaka gate | 182 | 181 | 182 | 159 | 164 |

The gate's gain grows with the danger and is zero in calm worlds. Averages barely help: the upper bound is what matters.

## Test 2, the operators
Lockworld: a new layout of rooms, keys and doors for each task. An operator is "fetch a key of colour i and open a door of colour j". Which operators exist and hold is learned; the way a trial is cut into operators is given by hand. Practice stops at depth 3. Half of the rules change halfway. A failed key often ruins the task. Everyone gets the same compute, certification trials included.

| Composer | Depth 1 | Depth 3 | Depth 6 | Depth 8 | Width 5 | Failures per operator |
|---|---|---|---|---|---|---|
| Certified only | 0.96 | 0.90 | 0.82 | 0.79 | 0.78 | 2.0% |
| All operators | 0.95 | 0.85 | 0.71 | 0.61 | 0.29 | 10.2% |
| Frequency library | 0.96 | 0.88 | 0.76 | 0.70 | 0.41 | 7.1% |
| Success-rate estimates | 0.99 | 0.96 | 0.92 | 0.89 | 0.88 | 2.7% |
| One step at a time | 0.98 | 0.96 | 0.92 | 0.89 | 0.85 | 2.7% |
| True rates known | 0.99 | 0.96 | 0.92 | 0.89 | 0.89 | 2.1% |

Certificates cut the error per operator to the floor, as H1 predicts. They cost trials and leave gaps, and a certified-only agent stops at a gap. With double the budget the gap narrows (0.87 against 0.92 at depth 6 to 8, 60 seeds); with half it widens (0.45 against 0.90).

## Checks made after seeing the results
These change no verdict. Code: `posthoc.py`; output: `posthoc.txt`.
1. **Own map was handicapped by my settings.** Its trust threshold was tuned with a 30-outcome window; the frozen run used 10. With 30, on the same seeds, own map scores 0.815 and certified operators 0.808: a tie (difference -0.007 ± 0.017).
2. **The earlier Planetes win depends on a cold start.** Without energy limits and without practice days, Planetes again recovers faster than epsilon-greedy in the pilot's maze (-33.9 ± 10.7 episodes). In random mazes that lead is unclear (-10.6 ± 11.6), though reward is higher (+30.4 ± 12.6). After 30 free practice days for everyone, Planetes recovers more slowly in both (+7.8 ± 3.7 and +24.4 ± 5.7). The likely reason, not tested directly: practice draws the same map that strays would have drawn.

## Limits
- **G2 was run where straying does not pay.** That favours whichever rule strays less. The fuel light strayed 2,844 steps, the gate 3,501. A world where straying pays could change the order.
- **Lockworld gave composition no job.** One step at a time matches a planner that knows the true rates. So the test shows the value of trust, not of composition, and it does not test H1 in full.
- The fuel light's best practice setting was the highest one tried, 90%.
- The practice seeds already suggested most verdicts. `PLAN.md` says which.
- The gate implements the overdraft half of the paper's rule. It leaves out the value-of-computation price.
- The library is a stand-in for library learning, not DreamCoder. Availability here means the agent's own habits, not a research community as in Alien Science.
- Toy worlds, one implementation, one author for design and rivals.

## What follows for the paper
- 7.6 (the gate is decorative): refuted against no gate, upheld against a fuel light. The plan's rule says: keep a spending limit, drop the certified interval from the gate.
- H1: certification does lower per-operator error and slow the decay. Success-rate estimates do it more cheaply.
- Any quote of "46 ± 18 episodes" should add: from a cold start, in one maze.

Files: `gate_world.py`, `operator_world.py`, `b_run.py`, `run_scored.py`, `analyze.py`, `results.json`, `raw/` (every run), `tuning/`, `HASHES.txt`.
