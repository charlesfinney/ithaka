# A dopamine signal inside a language model (2026-12-28)

**It learns, and with sleep it learns well. It does not beat good engineering.** Six of nine rules passed, three failed.

An open language model (Qwen2.5-1.5B-Instruct) handles one case at a time and learns only whether its answer was right. One number, reward minus expected reward, scales every change of weights. That is the reward prediction error, the signal dopamine carries in Luo, *Principles of Neurobiology*, p. 490-492. Here it is a computational analogy, not a claim about biology.

We published [the rules](RULES.md), code and settings in this repository before each scored run ([PR 35](https://github.com/charlesfinney/ithaka/pull/35)): version B at 18:50 UTC, version A's settings at 19:23 UTC.

## Result
Share right after the first 100 cases. Version B: 40 random orders. Version A: 3.

| Learner | B: patients | B: bank messages | A: patients |
|---|---|---|---|
| Untouched model | 41.9% | 41.7% | 41.6% |
| Reward only | 63.9% | 50.8% | 52.3% |
| Reward minus average reward | 69.5% | 51.1% | **63.2%** |
| **Dopamine: reward minus expected reward for this case** | 79.6% | 51.7% | 56.8% |
| Dopamine signal at the wrong moment (shuffled) | 43.0% | 42.1% | |
| **Dopamine plus sleep (replays 20 old cases per step)** | **89.4%** | **60.6%** | |
| Reward only, plus sleep | 56.7% | 25.8% | |
| LinUCB bandit, the engineering rival | 83.1% | 58.2% | |
| Dopamine plus sleep, without the language model | 89.5% | 51.1% | |
| Told the right answer every time (reference) | 91.5% | 58.0% | |

**Version A** changes the model's own last two layers. **Version B** keeps the model fixed, like a cortex, and adds a layer of weights that reads its last hidden state, like the synapses from cortex to striatum.

| Rule | Difference in points, 99% interval | Verdict |
|---|---|---|
| D1 It learns | patients +37.7 [34.9, 40.5], bank +9.9 [8.5, 11.4] | Passed |
| D2 The prediction matters | patients +15.7 over reward and +10.1 over average; bank +0.8 [0.2, 1.4] and +0.5 [0.0, 1.2] | **Failed**: clear on patients only |
| D3 The moment matters | patients +36.6, bank +9.5 [8.4, 10.7] | Passed |
| S1 Sleep adds something | patients +9.8 [8.8, 10.8], bank +9.0 [8.3, 9.6] | Passed |
| S2 It beats the bandit | patients +6.3 [5.6, 7.0], bank +2.4 [1.9, 2.9] | Passed, **but see below** |
| S3 Sleep needs the prediction error | at least +19.8 [18.8, 20.8] on both | Passed |
| M1 The language model contributes | patients -0.1 [-1.2, 0.9], bank +9.5 [7.5, 11.4] | **Failed**: bank messages only |
| A1 The model's own weights learn | +15.1 [12.7, 17.4] | Passed |
| A2 The prediction matters there too | +4.4 [3.1, 5.8] over reward, **-6.4 [-8.0, -4.8]** against average | **Failed** |

## What it means
- **A signal of surprise can teach a finished language model, one case at a time.** Give the same signal at the wrong moment and nothing is learned.
- **Sleep is where the prediction error earns its keep.** Replay with plain reward makes things worse, because old successes pile up without limit. A prediction error stops by itself once a case is learned.
- **How fine the prediction must be is open.** Inside the model, reward minus a running average beat our case-by-case critic. That is also a prediction error, only a cruder one.

## Red team
1. **"The rival was tuned badly."** This attack holds. After the run we gave the bandit the same way of exploring and 120 more settings. It then beat dopamine plus sleep by 1.3 points [0.8, 1.8] on patients and 3.0 [2.6, 3.4] on bank messages. So we do **not** claim to beat good engineering ([posthoc.py](posthoc.py), [posthoc.txt](posthoc.txt)). The bandit also learns from what it did not expect, with exact arithmetic instead of replay.
2. **"The language model does nothing."** Half right. A symptom checklist does as well on patients. On plain text the model adds 9.5 points.
3. **"This is old."** Largely right. Gao et al. ([arXiv:2203.10079](https://arxiv.org/abs/2203.10079)) trained a language model online from right-or-wrong feedback, without a prediction error. OLIVIA ([arXiv:2605.11169](https://arxiv.org/abs/2605.11169)) puts a bandit on a frozen model's hidden state. Policy gradients with a baseline, which subtract an expected reward, already train language models before release (GRPO, see [arXiv:2606.16733](https://arxiv.org/abs/2606.16733)). Another group reports neurons inside language models that track prediction errors ([arXiv:2602.00986](https://arxiv.org/abs/2602.00986)). We add a side-by-side measurement. We have not searched the whole field.

## Limits
- One small model, two sorting tasks with fixed answers, no free text.
- On patients the right answer is always among the 9 to 12 candidates.
- Version A had three orders and three settings per signal. Its orders differ by up to 5 points. In version A the average signal also ran with a softened choice, so its lead mixes two causes.
- Intervals cover the choice of cases, not of model or benchmark.
- An outside group has not repeated this.

Run it: [SETUP.md](SETUP.md). Raw answers: `raw/`. All numbers: `results.json`.
