# Late truth: rules, frozen before the scored run (2026-12-28)

Question: does truth that arrives late, from outside, improve what a language model learns from its own past answers?

- Data: DDXPlus as shipped in StreamBench (arXiv:2406.08747), medical diagnosis, made-up patients. Scored: all 1,764 test cases, one random order (seed 77), run once. Practice: 349 cases of the separate validation set, seen before this was written.
- Model: Qwen2.5-1.5B-Instruct, 8-bit, on a CPU. It picks from the patient's candidate diagnoses (about 9), greedy.
- Departures from StreamBench: candidates per patient instead of all 49 diagnoses (with 49 the model was right 13-19% of the time), shortened patient text, 2 earlier patients shown instead of more, similarity by shared findings.
- Outcome: right or wrong, 100 cases later, for a random 30% of cases.

Systems, all shown their 2 most similar remembered patients:
none; wait (stores an answer once confirmed); self (stores every own answer); loop (stores every own answer marked "not confirmed", then confirms it or deletes it when the outcome comes); instant (every outcome at once, stores right answers; the ceiling). Control without verdict: random (stores a random candidate).
The memo wanted a second look before storing. In practice, storing only confident answers did no better, for either system, so both store everything. The memo's name for "self" was Self-judge.

Score: share right after the first 100 cases. 95% intervals, 10,000 bootstraps over cases.
- V: void unless instant minus none is at least +2, interval above 0.
- L1: loop minus wait at least +2, interval above 0. Otherwise the loop dies.
- L2 (added, stricter than the memo): loop minus self at least +2, interval above 0. Otherwise late truth adds too little to the model's own guesses.
- T: if self minus wait is 0 or more, the thesis "only confirmed answers should become memory" dies, as the memo said.

What practice showed (249 cases): none 35, wait 37, self 52, loop 54, instant 55. So I expect V and L1 to pass, T to kill the thesis, and L2 to be close. The 2-point mark comes from the memo and was not moved.
