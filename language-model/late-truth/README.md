# Late truth: does outside truth that arrives late improve what a model learns from its own answers? (2026-12-28)

**The thirst loop survived. It passed both marks, but its lead over simply waiting shrank and then reversed.** The harder claim, that only confirmed answers should become memory, ended in a tie.
Rules frozen before the run (`RULES.md`, `HASHES.txt`), not registered publicly. 1,764 public test cases, one order, run once, no cost.

| Rule | Comparison | Points, 95% interval | Needed | Verdict |
|---|---|---|---|---|
| V | instant truth minus no memory | +35.7 [33.4, 38.1] | +2 | Test is valid |
| L1 | loop minus wait | +3.4 [1.6, 5.2] | +2, interval above 0 | Passed |
| L2 | loop minus self-judge | +4.0 [2.9, 5.2] | +2, interval above 0 | Passed |
| T | self-judge minus wait | -0.6 [-2.5, 1.3] | dies at 0 or more | Not killed, not shown: a tie |

| System | Right, all after case 100 | First quarter | Last quarter |
|---|---|---|---|
| No memory | 39.2% | 38.2 | 40.4 |
| Random candidates remembered (control) | 45.3% | 44.2 | 48.3 |
| Self-judge: remembers every own answer | 56.2% | 52.6 | 59.9 |
| Wait: only confirmed answers | 56.9% | 47.6 | 67.5 |
| Thirst loop: guesses, confirmed or deleted later | 60.3% | 56.7 | 63.9 |
| Instant truth (ceiling) | 74.9% | 64.2 | 82.2 |

## After the run (no verdict, `posthoc.txt`)
- Loop minus wait by quarter: see the last line of `posthoc.txt`. Guesses pay while confirmed cases are scarce and get in the way once there are enough.
- 1 in 3 of the loop's final memories is still wrong: 70% of cases never get an outcome.
- The loop's edge over self-judge stays near 4 points throughout.
- Copying the nearest remembered diagnosis, with no model at all, scores 56.4% on the loop's memories and 76.0% with instant truth. The model adds little here; the memory does the work.

## Red team
1. "Toy model." Holds: 1.5 billion parameters. A stronger model makes better guesses, so self-judge and loop could both gain. Untested.
2. "The candidates help." Holds. Each patient came with about 9 candidate diagnoses that always include the right one. That makes guesses better than they would be, and explains why even random memories add 6 points.
3. "Repeating cases." Holds. 49 diseases return again and again, so memory pays. In work without repeats it would not.
4. "One order." Holds. One stream, one outcome share (30%), one delay (100 cases).
5. "The rules changed from the memo." Holds. The second look was dropped after practice showed no gain. L2 was added and is stricter. The 2-point mark stayed.
Wording: RULES.md says the loop marks guesses "not confirmed". The mark lives in the memory and was not shown to the model.
Retrieval treats confirmed cases and guesses alike.

Rerun: `run.py test 1764 77 OUT none wait self:0 loop:0 instant random` (105 minutes on 4 CPU cores), `analyze.py OUT results.json`, `posthoc.py`. Model: OpenVINO/Qwen2.5-1.5B-Instruct-int8-ov. Data: appier-ai-research/StreamBench on Hugging Face.
