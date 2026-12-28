# A stress signal inside a language model (practice only, paused 2026-12-28)

**No rules are frozen, no scored run exists, and the stress signal itself was never scored, not even in practice.** These are practice numbers. They are not evidence. We publish them because they show how little there was to win.

**Question.** Can a stress signal stop a model from learning garbage, and still let it learn when the world really changes? In Ithaka, "stress" (cortisol) is a computational analogy, not a claim about biology.

**Signal.** Stress rises when recent errors exceed the usual level and practice on held-out cases brings no progress. The learning rate is multiplied by (1 - stress).

## What practice showed
A frozen Qwen2.5-0.5B reads bank messages (BANKING77). One added layer learns from the labels it is told. Now and then the labels turn into garbage. Now and then they change for good. Each method tried 60 random settings on the same 16 practice worlds; the table shows its best.

| Method | Share right | During garbage |
|---|---|---|
| Always learn at the same rate | 49.5% | 42.1% |
| **Perfect gate: knows when the garbage comes** | **51.6%** | 52.6% |
| Slow down when errors rise (no progress term) | 50.3% | 49.2% |
| Skip answers the model confidently disagrees with | 49.5% | 43.4% |
| Skip unusually surprising cases | 49.3% | 42.7% |
| Full stress signal | not scored | not scored |

- **Even a perfect gate gains only 2.1 points overall.** Inside the garbage it gains 10.4.
- The best setting of each method was picked on the same worlds that score it, so every number here flatters its method.
- A sudden rise in errors, without any progress term, already took 0.8 of those 2.1 points.

## Not finished
- The full stress signal, replay, a sandbox learner (`shadow`) and elastic weight consolidation (`ewc`) are in the code without results.
- `bedB.py` changes the model's own top two layers. It has never been run or checked.
- The test messages and the second half of the training messages stay unused.

## Prior work
RHO-LOSS ([arXiv:2206.07137](https://arxiv.org/abs/2206.07137)) comes closest. Skipping surprising cases follows loss truncation ([arXiv:2004.14589](https://arxiv.org/abs/2004.14589)).

## Rerun
1. `pip install numpy`
2. Put `train.jsonl` from huggingface.co/datasets/mteb/banking77 into `d/` as `bank-train.jsonl`.
3. `python tuneA.py fixed 60 16 4`. Replace `fixed` with `oracle`, `stress_err`, `smallloss` or `trunc`.

`d/feat-train-0.npz` holds the model's states for 6,000 training messages; `feat.py` made it. The states of the test messages are not included, because nothing used them. We reran the five best settings before publishing and got the same numbers. The first lines of `bedA.py` name a larger model; the states come from Qwen2.5-0.5B.
