# Noradrenaline test: second rules file, before the scored run (29 December 2026)

RULES.md, RULES-DETAILS.md and AMENDMENT-1.md stay in force and stay public, unchanged. Where this file differs, this file counts. Nothing has been scored, and the model has not been run on the scored job.

**Why there is a second file.** A model from another company looked for flaws in the rules and the code. It names itself deepseek-v4.1-flash-1214-abliterated: a DeepSeek model altered so that it no longer refuses requests. It found no fatal one and advised: change first. It read the files but could not run the code.

## 1. What a fail strikes: already narrowed in AMENDMENT-1.md
- **Old rule (28 December):** a fail strikes dopamine, serotonin, stress and noradrenaline.
- **New rule (29 December):** a fail strikes the noradrenaline signal only. Dopamine, serotonin and stress stand or fall on their own tests.
- **Order of events, all on 29 December, UTC.** 06:08: AMENDMENT-1.md with the new rule went public. 07:49: the review was finished. It had read the old rule and raised the same objection by itself: this test never runs the other three signals, so it can say nothing about them. 08:30: Charles Finney confirmed the new rule.
- **What we knew when we narrowed it.** The alarm had practice numbers but no scored result. The dopamine, sleep and serotonin tests already had scored results: dopamine passed 6 of 9 marks, dopamine with sleep passed 3 of 4, and serotonin missed its mark. So the change protects signals that had already done partly well, and it makes a fail less costly. Judge it with that in mind.
- **A pass is just as narrow.** It covers this signal, this small model that clings, and this wording. It says nothing about the other three signals.

Pass, fail and both deciding measures stay exactly as they were.

## 2. The arm that is told about each break
Rule "Invalid (a)" uses it. From the first call after a break until its first success with the new good tool, it uses temperature 30. At all other times it uses temperature 1. Practice chose both numbers.
It is not a ceiling. In practice the signal did slightly better (61.7% against 60.4% right on job 1). It only shows whether the task leaves room for a rule that reacts to breaks.

## 3. What makes the run invalid
Rule "Invalid (b)" now reads: someone shows that the code departs from the rules **in a part that can change the verdict**: the task, the model answers, the deciding arm, the fixed temperatures, the arm that is told about breaks, the two measures or the pass test. We correct any other slip in public, and the verdict stands.

## 4. Cost-adjusted success is success
All arms use the same number of tokens. So successes per 1,000 tokens equal the share of successful calls times a constant. The test does not show a gain in cost, only in success at equal cost. We report both numbers.

## 5. Noticing a break
RULES.md says "the 5th call after a break". The code reads the signal once 5 calls have been made since the break, just before the 6th. The code stays; these words replace the old ones. This decides nothing.

## 6. Proof of model and order
- `table.py` now saves the model folder, the SHA-256 of the model files, the time and the SHA-256 of the table of answers. It stops if its self-check fails.
- We publish the SHA-256 of the scored table before `score.py` runs on it.

## 7. Small corrections
- Tokens per call: 85 to 102 (also in RULES-DETAILS.md, point 7).
- `settings.json` holds the constants of the arms. The constants of the task and the pass test stand in the rules and in the code.
- An empty log reads "(none)". That text is in `table.py`, not in `prompts.py`.
- The count of 4,400 further candidates belongs to the second search (setting NF=1500). The first, faulty search tried about 4,900. Both also included the 2,000 with every part switched on.
- The rule from the model's own uncertainty: T = 8 x 0.8^(0.01 / entropy), at least 0.001, with the exponent capped at 200. The review called it a fixed temperature of 8. That is wrong: in practice its median was 0.001, because this model is nearly always certain.
- "Success in the first 20 calls after a break" is reported and decides nothing.
- `save_calls.py` also saves the temperature and the signal of the deciding arm.
- In RULES.md, u is the number that picks the tool. In `world.py` that number is called v, and u decides success.

## 8. Code
The scored run uses the folder `simulator-2/`. Its arms, task, measures and pass test equal those in `simulator/`. Changed: labels and comments, the Wilcoxon p-value printed next to the recovery result (now against the fixed temperature that recovers fastest; the verdict always used that one), the default model name, and the proofs in section 6. On practice job 1 both versions give the same verdict block. `HASHES-2.txt` lists the files.

Claude (Anthropic) wrote this file, the code and the check of the review.
