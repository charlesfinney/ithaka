# Noradrenaline test: rules fixed before the scored run (28 December 2026)

**Question.** A language model works with a tool. The tool breaks without notice and another one starts to work. Does a signal that raises the sampling temperature when work starts to fail help the model recover, compared with the best fixed temperature?

"Noradrenaline" is an analogy for one number in a program. It is not a claim about brains.

## The task
- Four tools do the same job. One is good at a time: it works with a chance of 95%, 80% or 65% (one third of the streams each). The other three work with a chance of 5%.
- The good tool changes after 25 to 45 calls (every length equally likely) to one of the other three. Nobody tells the model.
- One stream has 240 calls. The scored run has 3,000 streams, random seed 20261229.
- The model reads a log of its last 4 calls ("- Timber: worked") and names the next tool. The prompt is in `prompts.py`.

## The model
- Qwen3 with 1.7 billion weights (OpenVINO int8 version), frozen, no thinking step. We read its raw scores for the four tool names.
- We ask it once for each of the 4,681 possible logs. After that every stream is an exact replay from this table.
- The scored run uses a job (convert currencies) and tool names (Timber, Velvet, Compass, Marble) on which this model has not been run in this project. We fill that table only after these rules are public.

## The arms
Every arm has the same model, log, breaks and luck, and one model call per step. Only the temperature T differs.
Chance of a tool = exp(score / T), divided by the sum over the four tools. A uniform number u picks the first tool, in table order, whose running total of chances exceeds u. A second uniform number below the tool's chance of working means success.

**The deciding arm.** Before each call, from the results of all earlier calls:
1. Error e: starts at 0; after each call e moves 0.6 of the way to 1 (failed) or 0 (worked).
2. Stall s: calls since the last success, divided by 2, at most 1. Starts at 0. Before the first success, count all calls.
3. Strangeness g: share of the last 4 calls (always divided by 4) that were not a success of the tool that worked most recently. Before the first success, every call made counts as strange.
4. x = 0.5 e + 0.25 s + 0.25 g. Target = max(0, x - 0.4) / 0.6.
5. Signal N starts at 0. It moves 0.7 of the way up to a higher target, or 0.5 of the way down to a lower one.
6. Brake B starts at 0. After N moves, B moves 0.02 of the way to N.
7. **T = 0.1 x exp(8 x N x (1 - 0.5 B))**

**The deciding rival: the best fixed temperature.** Two versions, and the signal must beat both on each measure: the one tuned in practice (T = 5), and the one of 37 temperatures from 0.01 to 12 that turns out best on that measure in the scored run itself. The second gives the rival the benefit of hindsight.

## The two deciding measures
1. **Calls to recover:** calls after a break until the second of two successes in a row, 25 if that takes longer. Mean over the breaks of a stream that have at least 25 calls after them.
2. **Cost-adjusted success:** successes per 1,000 tokens. Prompts have the same length in all arms (87 to 104 tokens, by log length), so token use is equal.

## Pass, fail, invalid
- **Pass:** on both measures, against both versions of the rival, the signal has the better median over streams, a 99% interval for the mean paired difference that excludes zero, and a Wilcoxon signed-rank p below 0.01.
- **Fail:** anything else in a valid run. A tie on either measure is a fail. **Then we strike every brain-like signal from Ithaka, not only this one: dopamine, serotonin, stress and noradrenaline. Only the test harness stays.** Charles Finney set this consequence before the run.
- **Invalid:** (a) an arm that is told about each break beats the best fixed temperature by less than 2 successes per 100 calls, so the task leaves no room to win; or (b) someone shows that the code departs from these rules. We publish an invalid run too, with the reason, and repeat it only with a new job, new names and a new seed.
- One scored run. We publish the result whichever way it goes.

## Reported, but they decide nothing
- Does the signal notice? How well it separates the 5th call after a break from calls when the model is settled on the right tool (area under the curve), next to the model's own uncertainty.
- The same temperatures at the wrong moments: each stream gets the temperatures of another stream with equal reliability.
- A one-line signal: usual success minus recent success. A signal for lasting decline. A signal that only counts calls since the last success.
- A published rule that sets the temperature from the model's own uncertainty (EDT, arXiv:2403.14541). A ban on a tool that just failed twice in a row.
- Two rules without a model: win-stay, lose-shift (Nowak and Sigmund, Nature 1993), also with a shift only after two failures; and Thompson sampling with forgetting.
All constants are in `settings.json`.

## What practice changed
We say this openly because it limits what a pass can mean.
1. **First design, dropped.** Qwen3 with 4 billion weights and five tools. My wording made the model leave tools that worked, so every rule scored near chance. We then tried eight wordings.
2. **Second design, dropped.** The same model with better wording searched well by itself. Fixed temperature 0.1 got 60.5% right, and an arm told about every break got 61.0%. No signal had room to win. With the settings above, the signal would have made this model worse: 56.6%.
3. **This design.** We looked for a model that keeps a working tool but clings to a broken one, because that is the failure the signal is meant to cure. Qwen3 with 1.7 billion weights does this: after four failures in a row it repeats the same tool almost every time. Others have reported such repetition in small models (arXiv:2608.23651, arXiv:2612.08648).
So a pass would say: the signal cures a small model that clings. It would not say that better models need it.

## Tuning
- Practice used two other jobs with other names. Each candidate ran on 600 streams, the best 15 of each kind on 3,000 new ones; the goal was success per call.
- Candidates tried: 2,000 for the deciding arm with every part switched on, 4,400 more with parts switched off or free, 37 fixed temperatures, 378 for the one-line signal, 196 for lasting decline, 56 for EDT, 28 for the ban. We ran this whole search twice, because the first round had an error in the strangeness input.
- On one practice job the deciding arm got 61.7% right and recovered in 10.3 calls; the best fixed temperature got 43.4%, and the fixed one that recovers fastest needed 11.3 calls. The arm told about breaks got 60.4%. So a win is possible.
- In practice the three inputs together did no better than counting calls since the last success (62.2%). The brake did not help either.

## The strongest objections
1. **"You picked a model that fails."** True, see above. A pass covers only such models.
2. **"A counter does the same."** Probably true. The test asks whether a temperature signal beats a fixed temperature, not whether it needs three inputs.
3. **"A rule without a model may recover faster."** In practice win-stay, lose-shift recovered in 7.6 calls but got only 52.6% right. We report it next to the result.
4. **"It is a toy."** True: four tools, one job, a memory of four calls.

Claude (Anthropic) wrote the code and these rules for Charles Finney. A second implementation will replay the same model answers and the same random numbers.
