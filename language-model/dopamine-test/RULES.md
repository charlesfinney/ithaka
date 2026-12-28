# Rules, fixed before the scored run

Fixed on 2026-12-28. Version B settings are final. Version A settings follow in a separate commit before version A runs.

**Question.** Does a dopamine signal, reward minus expected reward, make a language model learn better from plain right-or-wrong feedback after release?

**Dopamine here** is one number that scales a weight change: `change = rate x (reward - expected reward) x activity`. It is a computational analogy of the reward prediction error in Luo, *Principles of Neurobiology*, p. 490-492. It is not a claim about how brains or language models work.

## Setup
- Model: Qwen2.5-1.5B-Instruct, open, on 4 CPU cores. It sees one case at a time, answers, and learns only whether the answer was right.
- **Version A, inside the model.** All attention and feed-forward weights of the last two of 28 layers change after every case. Rule: rate x signal x gradient of the log-probability of the given answer. The expected reward comes from a small critic that learns from the same signal.
- **Version B, cortex and striatum.** The model stays fixed. A new layer, one row of weights per answer, reads the model's last hidden state. Only the row of the given answer changes. The row's own output is the expected reward.
- **Sleep:** after each case, 20 random old cases are replayed with a fresh prediction error.
- Benchmarks made by others: DDXPlus patients through StreamBench (1,764 test cases, about 9 to 12 candidate diagnoses each, the right one always among them; versions A and B) and BANKING77 (3,080 test messages, 77 kinds; version B).
- Every learner got 60 random settings on separate practice cases, the same 4 orders each (version B). Version A got a small hand-made grid, listed in `practice/`, about the same size for each signal. Settings are in `settings.json`.

## Learners
| Name | Signal or method |
|---|---|
| frozen | No learning |
| dopamine | Reward minus expected reward for this case |
| reward | Reward only, with a tuned penalty for a wrong answer (the rule of Gao et al. 2022, arXiv:2203.10079, uses 1 and -0.1) |
| average | Reward minus the recent average reward |
| shuffled | A dopamine value from another recent case: right size, wrong moment |
| sleep, reward_sleep, average_sleep | The same signals with replay |
| bandit | LinUCB on the same hidden state, the strong engineering rival (as in OLIVIA, arXiv:2605.11169) |
| counts | Success rate per answer, ignores the case |
| *_no_model | Version B without the language model: symptom codes, or a bag of words |
| told | Told the right answer every time. A reference, not a rival |

## Measure
Share right after the first 100 cases, averaged over 40 random orders (version B, seeds 9000-9039) or 3 (version A, seeds 9100-9102). Differences are paired by case. Intervals are 99%, bootstrap over cases, 10,000 draws. They do not cover the choice of model or benchmark. The spread over orders is reported beside them.

## Pass marks
A comparison passes when its whole interval lies above zero.

| Rule | Passes when | Says |
|---|---|---|
| **D1** | B: dopamine beats frozen on both benchmarks | It learns |
| **D2** | B: dopamine beats reward AND average on both benchmarks | The prediction matters, not only the reward |
| **D3** | B: dopamine beats shuffled on both benchmarks | The moment matters, not only the size |
| **S1** | B: sleep beats dopamine on both | Replay adds something |
| **S2** | B: sleep beats bandit on both | It beats good engineering, not only a weak baseline |
| **S3** | B: sleep beats reward_sleep AND average_sleep on both | Replay needs the prediction error |
| **M1** | B: sleep beats sleep_no_model on both | The language model contributes |
| **A1** | A: dopamine beats frozen | The model's own weights learn |
| **A2** | A: dopamine beats reward AND average | The prediction matters there too |

A rule that holds on one benchmark only counts as failed, and the text says where it held.

**Falsification.** If D2 and A2 both fail, the prediction error adds nothing measurable here, and we say so.

## What we expect from practice
D1, D3, S1, S3 pass. S2 probably passes. D2 may fail on bank messages, where practice showed about one point. M1 probably fails on patients, because symptom codes already hold the answer. A2 looks open.

## Promises
One scored run. No setting changes after it. Every learner and every rule is reported. The code, the raw answers and the result go into this repository whichever way it ends. Anything looked at afterwards is labelled as such.

## Known limits, stated now
- One small model, two benchmarks, sorting tasks with fixed answers. No free text.
- The test files were seen before by us in one way: the untouched model's score on the patients (42%).
- The same patients served in our earlier late truth test, with another method.
- Prediction errors in machine learning are not new: LinUCB and the policy gradients that train commercial models use relatives of it. New would only be the measured comparison inside a language model that keeps learning after release, and we have not searched the whole field.

## Added before version A ran (version B was already scored)
Version A settings, chosen by the mean of two practice orders of 700 cases, three settings per signal: dopamine 52.0% (rate 0.0003), reward 51.4% (rate 0.0003, no penalty), average 54.0% (rate 0.001, softened choice). Untouched model 41.7% on the first order. So we expect A1 to pass and A2 to fail. Nothing else changed.
