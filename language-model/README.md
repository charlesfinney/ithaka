# Learning in a language model

Free tests of ideas from neurobiology on an open language model. Most run on four CPU cores. Failures stay here too.

| Test | Question | Outcome |
|---|---|---|
| [dopamine-test](dopamine-test) | Does reward minus expected reward teach a finished model from right-or-wrong feedback? | It learns, and replay of old cases ("sleep") lifts it further. Six of nine rules passed. A harder-tuned engineering rival still wins |
| [own-weights-sleep](own-weights-sleep) | Does sleep help when the model's own weights change? | Three of four marks passed: 68% right with dopamine and sleep, 57% awake only, 43% untouched. The engineering rival wins with 84% |
| [free-text](free-text) | Can dopamine plus sleep teach a model to write? | Mixed: two of five marks passed. It learned to write better from right or wrong alone, but one of four sleep runs forgot how to stop writing and stayed at 0%. The rival tipped over too |
| [late-truth](late-truth) | Does outside truth that arrives late improve what a model learns from its own answers? | Passed both marks, but the lead over simply waiting shrank and then reversed |
| [trust-probe](trust-probe) | When should you trust a model's verdict? | Two of three marks failed. The model's own signal worked, a record of past results did not beat it |
| [mechanism-hunt](mechanism-hunt) | Which untried brain mechanisms help? | Nine tried, one confirmed: lateral inhibition |
| [serotonin-patience](../serotonin-patience) | Does a patience signal help? | Missed its pass mark |
| [stress-test](stress-test) | Can a stress signal stop a model from learning garbage? | Paused, practice only. Even a perfect gate gained only 2.1 points |
| [sleep-test](../claims/evidence/sleep-test/part-1) | Which old cases should a model replay? | Replaying random old cases beat never replaying. None of 11 ways of choosing beat random |

These are computational analogies, not claims about biology.
