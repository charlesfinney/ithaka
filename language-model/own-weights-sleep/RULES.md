# Rules: sleep inside the model's own weights

**Question.** Does replay of old cases ("sleep") with a dopamine signal help when the language model's own weights change? The [first test](../dopamine-test) showed it for an added layer only.

## Setup
- Qwen2.5-1.5B-Instruct. All attention and feed-forward weights of its last two layers change. Feedback is right or wrong, nothing else.
- **Awake:** one change per patient. rate x signal x gradient of the log-probability of the answer given.
- **Asleep:** after each patient, 4 random old patients come back with the answer given then and the reward received then. The signal is worked out afresh with today's weights. So a sleeping learner makes five changes per patient, an awake one makes one.
- **Dopamine signal:** reward minus the model's present confidence in that answer, or minus a small learned critic. Practice picks.
- Every learner uses the same softened choice (temperature 3, answers drawn at 0.3). In the first test the average signal had this and dopamine did not.
- **Fresh patients:** 920 from the full public DDXPlus test part, about 20 for each of 48 diseases, none of them in the StreamBench files we used before (`fresh.py`). Findings are worded as in StreamBench; 51 of 1,619 patients found in both sets come out worded differently.

## Learners
frozen; dopamine, awake; average (reward minus running average), awake; dopamine + sleep; average + sleep; reward + sleep; and the engineering rival, a linear bandit on the frozen model's last hidden state.

Each awake or sleeping learner got 4 settings on practice patients, 400 cases, one order. Plain and average reward with sleep got 2 slower ones on top, because their best result sat at the slowest setting. The rival got 200 settings on 4 orders. Settings: `settings.json`, all practice runs: `practice.txt`.

## Measure
Share right after the first 100 patients. Four random orders, seeds 9200 to 9203, 40 for the rival (9200 to 9239). Differences paired by patient, 99% intervals, bootstrap over patients, 10,000 draws. The spread over orders is reported beside them.

## Pass marks: the whole interval lies above zero
| Rule | Comparison |
|---|---|
| **N1** Sleep helps | dopamine + sleep over dopamine awake |
| **N2** Sleep needs the prediction error | dopamine + sleep over reward + sleep AND over average + sleep |
| **N3** It beats the best awake signal so far | dopamine + sleep over average awake |
| **N4** It beats good engineering | dopamine + sleep over the rival |

**Falsification.** If N1 fails, sleep does not carry over to the model's own weights in this setting, and we say so.

**What practice makes us expect.** Practice: dopamine + sleep 62%, dopamine awake 54%, average awake 54%, average + sleep 50%, reward + sleep 49%. N1, N2 and N3 pass. N4 fails: the rival reached 87% on practice patients.

**Promises.** One scored run, no change of settings after it, every learner and rule reported, raw answers published whichever way it ends.

**Limits known now.** One small model, one task, right answer always among the candidates. Four orders. The number of changes differs between awake and asleep by design, so N1 measures sleep together with its extra computation.
