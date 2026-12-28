# Side test: signals that tune themselves

Written 2026-12-28, before the chemistry agent was scored on its tuning seeds (six smoke-test runs checked that the code works). It has no vote on the deciding test.
The four signals are engineering analogies, not biology. Source of the mapping: Doya (2002), Metalearning and neuromodulation, Neural Networks 15(4-6), 495-506. Noradrenaline is a test ingredient, not a sixth pillar.

| Signal | What it senses | What it turns |
|---|---|---|
| Dopamine | learning progress against its usual level | share of budget strayed (up), randomness (down), patience (up) |
| Stress | unmet everyday need against its usual level | share strayed (down), patience (down), randomness (up) |
| Noradrenaline | result of dopamine and stress | randomness of the choice |
| Serotonin | result of dopamine and stress | patience only: how long a stray stays with one skill |
A slow loop also lets the three base settings drift toward what left the agent better prepared.

Same worlds, seeds and measure as the deciding test (new kinds solved on arrival, eras 31-60). 99% t intervals.
| Rule | The chemistry agent passes only if |
|---|---|
| C1 | it beats the same agent with the best fixed settings, whole interval above 2 points |
| C2 | it beats staying home, random straying and least-tried-first, all three intervals above 0 |
PASS = C1 and C2. Anything else = FAIL.
Why 2 points: maze test 4 called a lead under 2 points small. The bar is lower than the deciding test's 5 because this asks whether one added part earns its place, not whether the project continues.
Settings: 240 for the fixed agent; then 240 combinations of gains on top of its 10 best. So the chemistry agent starts from the best its rival has.
Reported, no verdict: each signal switched off, the links between signals switched off, the slow loop switched off.
If C1 passes and C2 fails: self-tuning helps the learning-driven agent, but a simple rule still does better.
