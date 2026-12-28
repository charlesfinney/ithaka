# Result: self-set patience missed its pass mark (28 December 2026)

Rules, pass marks and forecast were public before this run: [RULES.md](RULES.md). Scored once on 350 fresh coding jobs, 8,400 real tries by Qwen2.5-Coder-0.5B-Instruct, 200 simulated workplaces.

**Neither version of the signal passed.** Both led the best fixed patience, by more than the 2 points asked, but both 99% intervals include zero.

| Mark | Signal | Foresight (second version) |
|---|---|---|
| S1: beats the best fixed patience (+2 points, interval above 0) | +2.4 [-1.7, 6.1] **missed** | +4.2 [-0.2, 8.6] **missed** |
| S2: beats its own patience levels at the wrong moments | +4.1 [0.9, 11.9] **passed** | +6.7 [2.7, 14.6] **passed** |
| S3: beats every simple rule | **missed** | **missed** |

Because no version passed S1, the planned confirmation with a larger model was not run.

| Policy | Score (100 = patience tuned for that very workplace) | Jobs solved per life |
|---|---|---|
| Average opening rule: spend on tries what opening a job costs on average | 97.8 | 143.6 |
| Foresight | 97.5 | 143.2 |
| Opening rule, this job's own opening cost | 96.4 | 142.3 |
| **Signal** | **95.6** | **140.5** |
| One fixed patience for all workplaces | 93.3 | 136.5 |
| Signal's patience at the wrong moments | 91.6 | 134.0 |
| Fixed number of tries | 91.0 | 136.3 |
| Bandit over the number of tries | 88.7 | 132.0 |
| Cost rule | 87.9 | 128.9 |

## What this says
- **Shown:** when patience moves matters. The same patience levels at the wrong moments cost 4 to 7 points.
- **Not shown:** that patience which sets itself beats one well-chosen fixed patience.
- **The strongest rival is one line long.** Spending as much on tries as it costs on average to open a job scored highest. The signal trails it by 2.2 points [-0.4, 5.8] and foresight by 0.3 [-1.3, 2.4]; neither gap is clear.
- **Forecast:** we expected S1 and S2 to pass and S3 to fail. S1 was wrong.

## Red team
1. "Only the tries are real." Holds. The workplaces, their opening costs and their shifts are simulated.
2. "350 jobs are too few." Partly holds. The intervals are 8 to 9 points wide, so the test could miss a true gain of 2 to 4 points. It also cannot show one. More jobs would be a new test with new rules, not a rescue of this one.
3. "The model itself has no patience here." Holds. The signal steers when the model stops. It changes neither its weights nor its words.
4. "One small model, one kind of work." Holds.

## Deviations
- `score.py` printed intervals only for the main signal and lacked the wrong-moments control for foresight, although the rules promise both. `score_both.py` adds them, with the same random draws. It was written after the main signal's result was known. It reproduces every earlier number, and no setting changed.
- The confirmation run started automatically on foresight's average alone. It was stopped after a few jobs, unjudged, once the interval showed that foresight had missed S1.

## Rerun
`pip install numpy numba`, then `python score_both.py data/scored.jsonl out.json` (about 5 minutes on 4 cores). Every model answer is in `data/raw-scored.jsonl.gz`.
