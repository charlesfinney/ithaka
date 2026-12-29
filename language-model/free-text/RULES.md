# Free text: rules, fixed before the scored run (2026-12-29)

**Question.** Can a language model learn to write better text from right or wrong alone, by dopamine plus sleep in its own weights? A learner that picks from a list cannot do this task.

## Task and scoring
- WikiSQL (public): a question about a table, answered with one database query, written word by word by Qwen2.5-1.5B-Instruct.
- **Right** means: the query runs and returns the same values as the reference query. Text ignores case, numbers are rounded to 3 decimals. Everything else is wrong. No person or model judges the text. Scoring was fixed before practice (`task.py`).
- Scored: 400 random questions from the test part, one per table, none used before by us. Practice: 300 from the validation part.
- Each learner hears only right or wrong, once, after its answer. It never sees the reference.

## Learners
- **Dopamine:** result minus the model's own present probability of the answer it wrote. One change of the last two layers per question: rate x signal x gradient.
- **Sleep:** a second change per question, from 4 random old answers with their old results and a fresh signal.
- **Plain reward with sleep:** the same, but only right answers change the weights.
- **Rival (examples):** weights fixed. Its own confirmed-right answers to the most similar past questions go into the prompt, found with a standard search model (bge-small). StreamBench ([arXiv:2406.08747](https://arxiv.org/abs/2406.08747)) reports this as a strong method.
- **Advice:** one sentence from a person: put column names in double quotes and text in single quotes, use only table t. One rival and one learner get it, so that both sides know the same.

Reward minus its running average is left out: in practice it destroyed the model's writing at every one of four rates.

## Practice (300 questions, one order; share right after the first 100)
| | Settings tried | Best |
|---|---|---|
| Untouched / with advice | - | 39.5% / 46.5% |
| Dopamine with sleep | 5 | 63.5% |
| Dopamine awake | 4 | 53.5% |
| Plain reward with sleep | 4 | 58.0% |
| Examples | 3 | 41.5% |
| Dopamine with sleep and advice | 4 | 71.0% |
| Examples with advice | 4 | 75.5% |

All runs: `practice.txt`. A run with 16 examples and no advice was stopped after 50 questions because of its cost; it stood at 32%, level with the others. One order is noisy: a difference of 5 points means little.

## Pass marks
Share right after the first 100 questions. Four random orders (seeds 9300 to 9303). Differences paired by question, bootstrap over questions, 10,000 draws. A mark passes when the 99% interval lies above zero.

- **W1** Dopamine with sleep beats the untouched model.
- **W2** It beats dopamine awake.
- **W3** It beats plain reward with sleep.
- **W4** It beats the rival that has the same feedback and no advice.
- **W5** With the same advice on both sides, it beats the rival.

**Expected:** W1 and W4 pass, W2 and W3 are open, W5 fails.

**Falsification.** If W4 and W5 both fail, dopamine with sleep has no advantage where text must be written, and we say so. If only W4 passes, the advantage exists only until a person writes one sentence of advice, and we say that.

**Promises.** One scored run, no change of settings, every learner reported, raw answers published whichever way it ends.

**Limits known now.** One small model, one kind of text with a checkable answer. Much of the learning may be one habit: quoting names. Changing two of 28 layers with a plain learning rule; standard fine-tuning tools were not tested. Dopamine and sleep are computational analogies, not claims about biology.
