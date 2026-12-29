# Sleep inside the model's own weights (2026-12-29)

**Sleep carries over to the model's own weights. Three of four marks passed. Good engineering around the model still wins by a wide margin.**

An open language model (Qwen2.5-1.5B-Instruct) answers one patient at a time and learns only right or wrong. Reward minus the model's own confidence, a dopamine signal, scales each change of its last two layers. In sleep, it relives 4 random old patients after each new one. [Rules](RULES.md), code and settings were public before the run ([PR 50](https://github.com/charlesfinney/ithaka/pull/50), 00:03 UTC). The 920 patients are fresh: none of our earlier tests used them.

## Result: share right after the first 100 patients
| Learner | Right | First quarter | Last quarter |
|---|---|---|---|
| Untouched model | 43.4% | 43.8% | 41.6% |
| Dopamine, awake only | 56.7% | 46.2% | 61.1% |
| Reward minus average, awake only | 57.8% | 50.4% | 61.0% |
| Reward only, with sleep | 52.4% | 46.0% | 57.0% |
| Reward minus average, with sleep | 39.7% | 41.8% | 37.9% |
| **Dopamine, with sleep** | **68.1%** | 54.9% | 72.6% |
| Engineering rival (linear bandit beside the fixed model) | **83.7%** | 54.4% | 92.6% |

Four random orders, 40 for the rival. The quarters cover all 920 patients.

| Rule | Dopamine with sleep, minus the other. Points, 99% interval | Verdict |
|---|---|---|
| N1 Sleep helps | +11.4 [9.2, 13.5] over dopamine awake | Passed |
| N2 Sleep needs the prediction error | +15.7 [12.7, 18.7] over reward with sleep, +28.4 [25.2, 31.6] over average with sleep | Passed |
| N3 It beats the best awake signal | +10.3 [8.1, 12.5] over average awake | Passed |
| N4 It beats good engineering | -15.6 [-18.5, -12.8] against the rival | **Failed**, as we expected in public |

## What it means
- **With sleep, the prediction error did best by far.** Average reward did worse with sleep than awake, and ended below the untouched model. Plain reward with sleep beat the untouched model, but we did not run plain reward awake, so we cannot say whether sleep helped it. Our explanation, not tested: dopamine fades once the model expects the reward, while the average signal keeps punishing old mistakes.
- **Awake, the kind of signal hardly matters.** Dopamine and the average tied: -1.1 [-3.1, 0.9]. In the [first test](../dopamine-test) the average won by 6.4 points. There it also ran with a softened choice, which dopamine did not have. Here both used the same choice rule, and the lead is gone. The patients are new too, so we cannot say which change removed it.
- **Changing a language model's own weights is the hard way.** For a sorting task, a small learner beside the model learns faster and costs seconds instead of 40 minutes.

## Red team
1. **"Sleep is only more computation."** Holds in part. The sleeper makes five changes per patient, the waking learner one. We did not test one bigger change per patient, except that practice tried faster learning rates and they did worse. The two other signals had the same extra computation and stayed far behind.
2. **"You tuned your own version best."** Each learner had 4 settings; the two weaker sleepers got 6, the rival 200. Practice used 400 patients, in one order for the learners and four for the rival, so every choice is noisy.
3. **"This is known."** Experience replay and policy gradients are old. Gao et al. ([arXiv:2203.10079](https://arxiv.org/abs/2203.10079)) trained a language model online from right-or-wrong feedback, without replay of this kind. We have not searched the whole field.

## Limits
One small model, one task, the right answer always among the candidates, the last two of 28 layers, 920 patients. Whether the model forgot other skills was not measured. An outside group has not repeated this.

Dopamine and sleep are computational analogies here, not claims about biology.

Rerun: follow [SETUP.md](../dopamine-test/SETUP.md), then `python fresh.py DIR` with `test.csv` and `validate.csv` of huggingface.co/datasets/aai530-group6/ddxplus in DIR, `python lm.py fresh 2 0 2`, `python lm.py fresh 2 1 2`, `python rivals.py fresh`, `python score.py dopamine_sleep 0`. `python analyze.py` recalculates every number from `raw/`.

_Corrected 2026-12-29, shortly after publication: the first version said that only the prediction error survives replay, and that equal settings explain the tie awake. The data do not show either. No number changed._
