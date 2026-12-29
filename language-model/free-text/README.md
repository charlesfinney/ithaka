# Free text: can dopamine plus sleep teach a model to write? (2026-12-29)

**Mixed: two of five marks passed. The model learned to write better from right or wrong alone. Sleep did not pay this time: one of its four runs forgot how to stop writing and never got another answer right. The mark we passed against the rival is weaker than it looks.**

Qwen2.5-1.5B-Instruct answers a question about a table by writing a database query, word by word. It hears only right or wrong. [Rules](RULES.md), code and settings were public before the run ([PR 58](https://github.com/charlesfinney/ithaka/pull/58), 2026-12-29 10:11 UTC). 400 fresh questions, four random orders.

## Result: share right after the first 100 questions
| | Mean | Each of the four orders |
|---|---|---|
| Untouched model | 33.2% | 33, 33, 34, 33 |
| Dopamine, awake only | 51.6% | 47, 54, 55, 51 |
| **Dopamine with sleep** | **44.7%** | 62, **0**, 60, 56 |
| Plain reward with sleep | 44.8% | 30, 66, 30, 54 |
| Rival: own confirmed answers as examples | 41.0% | 33, 71, 31, 29 |
| *With one sentence of advice from a person:* | | |
| Untouched model | 47.3% | 47, 49, 47, 46 |
| **Dopamine with sleep** | **64.7%** | 67, 66, 59, 67 |
| Rival: own confirmed answers as examples | 50.2% | 70, 32, 68, 31 |

| Mark | Points, 99% interval | Each order | Verdict |
|---|---|---|---|
| W1 Learns to write: over the untouched model | +11.4 [5.9, 16.9] | +29, -33, +26, +23 | Passed |
| W2 Sleep helps: over dopamine awake | -6.9 [-11.0, -2.9] | +16, -54, +5, +5 | **Failed** |
| W3 Over plain reward with sleep | -0.2 [-3.9, 3.8] | +33, -66, +31, +2 | **Failed** |
| W4 Over the rival, same feedback | +3.7 [-1.7, 9.0] | +29, -71, +29, +27 | **Failed** |
| W5 Over the rival, same feedback and advice | +14.5 [9.6, 19.4] | -3, +34, -9, +36 | Passed, see below |

We had expected W4 to pass and W5 to fail. Both went the other way.

## Read this before quoting it
The intervals cover the luck of the questions, not the luck of the order. The order turned out to matter more. We fixed that method in advance and it was a poor choice: four orders are too few for learners that can tip over. **Only two gains hold in all four orders, and we had not set a mark for either:**
- Dopamine awake over the untouched model: +18.3 [13.6, 23.6], orders +14 to +21.
- Dopamine with sleep and advice over advice alone: +17.3 [11.7, 22.8], orders +12 to +21.

## Why runs tipped over (found after the run)
**The learner that could not stop.** In the second order, the first three answers were wrong. Each wrong answer pushed down everything in it, also the sign that ends an answer. From the fourth question on, the model wrote a query and then kept going until it was cut off. An answer without an end is wrong. So it was never right again, and as its confidence in each answer sank (never above 8% after question 50), so did the signal that could have changed it. Sleep replayed the same failures.

**The rival that copied its first success.** Names with spaces need double quotes. If the rival's first confirmed answer had quotes, almost all later answers had them: about 70% right. If it had none, almost none had them, even with the advice in plain sight: about 31% right. One success set the style for 400 questions.

## What it means
- **Weights can learn a writing habit from right or wrong alone.** Much of it is one habit: with sleep, the share of queries with quoted names rose from about 44% in the first quarter to about 72% in the last, in the three runs that worked. Untouched, it stays near 12%.
- **One sentence from a person is worth about as much:** +14.1 points at once. Learning on top of it added another 17.
- **W5 does not show that we beat good engineering.** One good example, written by hand at the start, would probably keep the rival from tipping. Where it did not tip, it won by 3 and 9 points.
- **Dopamine needs a guard against early bad luck.** Candidates: never punish the end sign, start with small steps, or explore more after a run of failures. That last one is the job we gave to noradrenaline. None is tested.

## Limits
One small model, one kind of text with a checkable answer, two of 28 layers, a plain learning rule. Standard fine-tuning tools were not tested. In practice, reward minus its running average destroyed the writing at all four rates, so we left it out. Other skills of the model were not measured. The rival method follows StreamBench ([arXiv:2406.08747](https://arxiv.org/abs/2406.08747)), which also tests on database queries. Nobody outside the project has repeated this.

Dopamine, sleep and noradrenaline are computational analogies here, not claims about biology.

Rerun: put the WikiSQL parquet files (huggingface.co/datasets/Salesforce/wikisql, converted branch) in `/tmp/w`, Qwen2.5-1.5B-Instruct in `/tmp/m/q15` and bge-small-en-v1.5 in `/tmp/m/bge`. Then `python score.py 3`, `0`, `1`, `2` (about 10 hours on 4 cores). `python analyze.py` recalculates every number from `raw/`.
