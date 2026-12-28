# Mechanism hunt: nine untried brain mechanisms on a frozen language model (2026-12-28)

**Exploratory screen. 9 mechanisms tried, 18 screens, 2 passed, 1 confirmed on fresh data: lateral inhibition.**
It beats the plain dopamine learner on both tasks, ties the engineering rival LinUCB on patients, and adds nothing on top of LinUCB.
Rules were fixed before any screen ran (`RULES.md`, hashes in `RULES.sha256`). Not registered publicly. Free: 4 CPU cores, no cost.

## Setup
The bench from the dopamine test: a frozen Qwen2.5-1.5B-Instruct is the cortex; one learned row per answer reads its last hidden state.
It learns only from right or wrong. Base rule (dopamine): `W_a += rate * (r - W_a.h) * h`. Each mechanism is ONE change to that rule (`mech.py`).
Tasks: DDXPlus patients (about 9 candidate diagnoses each, via StreamBench) and BANKING77 bank messages (77 kinds, no candidate list).
Measure: share right after the first 100 cases. Each learner and rival gets 60 random settings on practice data.

## The nine mechanisms: one job, one equation, prior art
| Mechanism (Luo page) | One job | One line | Machine learning already has | Screen: points over dopamine, patients / bank (fresh practice orders) |
|---|---|---|---|---|
| Lateral inhibition (p.140) | A confirmed winner silences its rivals | if right: `W_k -= lam*rate*(W_k.h)*h` for every other candidate k | Softmax cross-entropy over all classes | **+2.3 / +2.6, passed** |
| Habituation (p.467) | Familiar inputs teach less | `rate_t = rate*(1 - lam*max cos(h, last 50 inputs))` | Count-based novelty, deduplication | +1.3 / +1.0 |
| Acetylcholine (Yu & Dayan 2002) | Learning rate follows expected uncertainty | `rate_a = rate*U_a/0.25`, `U_a += beta*(e^2 - U_a)` | Kalman gain, Adagrad | +0.2 / +0.6 |
| Critical period (p.188) | Plasticity closes with experience | `rate_t = rate*(t0/(t0+t))^p` | Learning-rate decay; Achille et al. 2019 | -0.9 / +1.7, passed, then failed confirmation |
| Homeostatic scaling (p.458) | Rows drift multiplicatively to a common strength | `W_k *= (mean norm/norm_k)^eps` | Weight normalization; synaptic balance (arXiv:2405.09688) | -1.6 / +1.5 |
| Synaptic tagging and capture (p.463) | Small changes stay provisional unless a strong event follows | tags `T_a += rate*e*h`, decay `1/tau`; if `|e|>theta`: `W += T` | Clopath 2008; Luboeinski & Tetzlaff 2021; review arXiv:2405.16922 | -2.0 / +1.5 |
| Short-term facilitation (p.470) | A fast decaying copy of each change | `F_a += fr*rate*e*h`, `F *= 1-fd` | Fast weights (Ba et al. 2016, arXiv:1610.06258) | -0.7 / -0.2 |
| Extinction (p.485) | Losses build a separate inhibitory memory | wins to `W`, losses to `N` with rate `neg`, score `(W-N).h` | Opponent learning (Collins & Frank 2014), asymmetric rates | -2.1 / +0.9 |
| Mushroom body / granule expansion (pp.236, 357) | Random sparse expansion, k winners take all | `z = kWTA(R h)`, ~6 inputs per cell, then the base rule on z | FlyHash (Dasgupta 2017), FlyModel (arXiv:2107.07617) | -5.8 / -1.4 |

Screen pass mark: +1.5 points on one task and no worse than -1 on the other. Practice levels: dopamine 74.8% / 45.3%; LinUCB 79.0% on patients.

## Confirmation on the untouched test files (40 orders, 95% paired bootstrap over cases)
| Comparison | Patients (1,764) | Bank (3,080) | Verdict |
|---|---|---|---|
| Lateral inhibition minus dopamine | +3.2 [+2.6, +3.8] (82.3% v 79.2%) | +2.6 [+2.2, +3.0] (51.8% v 49.2%) | **Confirmed on both** |
| Critical period minus dopamine | not run (did not pass there) | +0.5 [+0.0, +1.0] | Not confirmed |
| Lateral inhibition minus LinUCB (no verdict) | -0.6 [-1.4, +0.2] (82.3% v 82.9%) | not run: LinUCB tuning on bank was stopped unfinished | Tie on patients |
| POST HOC: LinUCB with lateral inhibition minus LinUCB | -1.2 [-1.9, -0.5] | not run | Hurts, untuned |

Scored test runs: 7 (dopamine x2, lateral inhibition x2, critical period x1, LinUCB x1, post hoc x1).

## Red team
1. "It is not a brain mechanism, it is bookkeeping." Holds. With one right answer per case, a right answer tells the learner every other candidate was wrong. Lateral inhibition is the cheapest way to use that. Cross-entropy training does the same.
2. "LinUCB already gets it." Holds on patients: a tie, and adding the trick to LinUCB lost 1.2 points. What lateral inhibition buys is LinUCB's accuracy without its matrix per answer (one vector update per candidate, no inverse).
3. "Equal tuning budgets favour nothing, but 60 random settings are noisy." Holds for the small screen differences (under 2 points). Several mechanisms won their best setting partly by drawing a better learning rate. The confirmed gain is larger than that noise and held on fresh data.
4. "Toy setting." Holds. One small model, a plastic layer on top, two classification tasks with repeats.
5. Not tried: STDP, sensitization, reconsolidation, neurogenesis, pruning, place and grid cells, oxytocin, hypocretin.

## Rerun
Features: `feat2.py SPLIT PART PARTS` (same features as the dopamine bench), bank states via the dopamine test's `bank.py`.
Screen: `python mech.py tune MECH patients|bank`. Confirmation: `python confirm.py MECH TASK settings/set-MECH-TASK.json`, then `python analyze.py A B TASK`.
Needs the dopamine test's `rivals.py`, `lm.py`, `learn.py`, `bank.py` alongside. Raw right/wrong per order and case in `raw/`.
