# Ithaka Diffusivity

[![Black-and-white portrait of a woman with a headband, a slight smile and blue-green eyes. Text: Ithaka: a machine that wants to know. AI that explores, learns and brings home what works. Orbis Tertius Neolab. The portrait is AI-generated.](img/ithaka-wide.jpg)](https://charlesfinney.github.io/ithaka/dopamine-hacking/)

**[Watch the demo: Dopamine Hacking](https://charlesfinney.github.io/ithaka/dopamine-hacking/)** · [Code and logs](dopamine-hacking/code) · [What we know, what broke](https://charlesfinney.github.io/ithaka/claims/)

**We are giving AI the chemistry of a mind: dopamine to learn, an alarm to try something new, serotonin for patience, stress to know when to stop. It's math, not biology.**  
Charles Finney and Nathanael J. Bocker ([@TheRevEngineer1](https://x.com/TheRevEngineer1)), co-authors.

Site: https://charlesfinney.github.io/ithaka/ · Sister project: [Old Saws, New Proofs](https://charlesfinney.github.io/old-saws-new-proofs/) · Ask agent Amelia Peel (AI, calls recorded): call +1 (332) 249-3276

## Latest results

Updated 29 December 2026. We add every result here, failures too. Practice numbers show where a test is heading. They are not results.

| Test | Status | What we see |
|---|---|---|
| **The alarm (noradrenaline)** | Reviewed, not run yet | Does it help a small model let go of a broken tool? The rules were public before the scored run. The limit: we chose a model that clings to a broken tool (Qwen3, 1.7 billion weights). In practice, a larger one searched well by itself and left no room to win. An outside review is in. A DeepSeek model, altered so that it no longer refuses requests, read the rules and the code, but could not run them. Its verdict: change first. It found no fatal flaw, eight serious points and eight minor ones. We published the review unedited and answered it with a second rules file. The pass marks did not change. The scored run has not started. [Review](claims/evidence/noradrenaline-test/OUTSIDE-REVIEW-1.md) · [Second rules](claims/evidence/noradrenaline-test/RULES-2.md) · [Rules and pass marks](https://charlesfinney.github.io/ithaka/claims/#ithaka-014) |
| **Dopamine** | Mixed: 6 of 9 marks passed | Can learning from surprise teach a finished language model, one case at a time? Yes. With replay of old cases, a small layer added to a fixed model got 89.4% of made-up patients right (41.9% untouched) and 60.6% of bank messages (41.7% untouched). Three marks failed. On bank messages, surprise did not clearly beat simpler reward signals. The language model itself added nothing on patients. And when the model's own weights changed, reward minus a running average did 6.4 points better [4.8, 8.0]. That last gap did not repeat on fresh patients (-1.1 [-3.1, 0.9]). The catch: after the run we tuned the engineering rival harder, and it beat dopamine with replay by 1.3 points on patients and 3.0 on bank messages. We do not claim to beat good engineering. [Result and raw data](language-model/dopamine-test/README.md) |
| **Dopamine and sleep inside the model** | 3 of 4 marks passed | Does sleep still help when the lessons change the model's own weights? Yes. On 920 fresh made-up patients, dopamine with sleep got 68.1% right, dopamine awake 56.7%, the untouched model 43.4%. Sleep added 11.4 points [9.2, 13.5]. With sleep, dopamine did best by far: it beat plain reward with sleep by 15.7 points and average reward with sleep by 28.4. The catch: a simple engineering learner beside the fixed model got 83.7%, 15.6 points more [12.8, 18.5]. We had said in public that we expected that. [Result and raw data](language-model/own-weights-sleep) |
| **Teaching a model to write** | Mixed: 2 of 5 marks passed | Can dopamine and sleep teach a model to write, here database queries, from right or wrong alone? Partly. Untouched, it got 33% of 400 fresh questions right. Dopamine awake got 52%, and it gained in all four question orders. Dopamine with sleep got only 45% on average (62, 0, 60, 56), so sleep failed its mark. In one run, early failures taught the model never to stop writing, and it was never right again. With one sentence of advice from a person, the untouched model got 47%, and dopamine with sleep 65%. The catch: we passed the mark against the engineering rival only because the rival copied a bad first answer in two of four runs. In the other two it won. We do not claim to beat it. [Result and raw data](language-model/free-text) |
| **Serotonin** | Missed its mark | Does patience that sets itself solve more coding jobs with the same number of tokens? Not shown. It led the best fixed patience by 2.4 points, but the 99% interval includes zero [-1.7, 6.1]. A second version led by 4.2 and also missed [-0.2, 8.6]. Timing did matter: the same patience at the wrong moments did 4.1 points worse [0.9, 11.9]. The catch: a one-line rule scored highest. The model's tries were real, the workplaces simulated. [Result and raw data](serotonin-patience/RESULTS.md) |
| **Late truth** | Passed, with a catch | A model stores its own guesses, and the world later confirms or deletes them. That beat waiting for confirmed cases by 3.4 points [1.6, 5.2] and trusting its own judgement by 4.0 [2.9, 5.2]. The catch: the lead over waiting reversed in the last quarter. One small model, 1,764 made-up patients. [Files and raw data](language-model/late-truth) |
| **Trust record** | Failed | Does a record of past results in each field tell you when to trust a model? No: it did 1.6 points worse than asking the model twice. Asking twice beat chance by 7.8 points. Even when both answers agreed at full strength, 17% were wrong. [Files and results](language-model/trust-probe) |
| **Nine more brain mechanisms** | One of nine held | We took nine mechanisms from a neurobiology textbook and gave each one change in the learner. Eight failed. One held on fresh data, lateral inhibition: when an answer proves right, its competitors get pushed down. It beat the plain dopamine learner by 3.2 points [2.6, 3.8] on made-up patients and 2.6 [2.2, 3.0] on bank messages. The catch: standard training already does this, and on patients it only tied with the strongest rival, a standard method called LinUCB. The bank comparison with LinUCB is unfinished. [Files and raw data](language-model/mechanism-hunt) |
| **Sleep** | Mixed: sleep paid, choosing did not | Sleep pays. Choosing what to relive does not. A small layer on a fixed language model that replays random old cases beat one that never replays by 11.8 points [11.3, 12.3] on bank messages and 7.2 [6.7, 7.7] on a second dataset. Surprise-first replay failed: it lost to random replay by 0.7 points [0.5, 0.9]. None of 11 ways of choosing cases beat random. The catch: the gain comes from extra training on old cases, and replay is known prior work. LinUCB, a standard method, beat random replay by 15.0 points, with far more computing. [Result and raw data](claims/evidence/sleep-test/part-1) |
| **Stress** | Paused | No scored result yet; paused. Practice was sobering: even a perfect gate that knows when the lessons are garbage gained only 2.1 points. That is a practice number, not a result. [Code and data](language-model/stress-test) |

## The idea

Today's AI waits for a prompt. Ithaka is built to want to know. We take four signals from the brain and give each one job inside a language model. Each signal is a number, worked out while the model runs.

| Signal | Says | Its job in the model | Status |
|---|---|---|---|
| **Dopamine** | Learn | The bigger the surprise, the more strongly a lesson changes the model | 6 of 9 marks passed |
| **The alarm** (noradrenaline) | Try something new | When success drops below its usual level, the model gets bolder | Tested first |
| **Serotonin** | Wait | Sets how long the model keeps at a hard job before it moves on | Missed its mark |
| **Stress** (cortisol) | Protect | When errors stay high and practice doesn't help, learning stops and old knowledge stays safe | Not scored yet |

**Where this is going:** one hundred days alone in a world it has never seen. It comes home with tools it invented, and they solve problems twice as deep as any we showed it. That is the goal, not a result.

**Where we stand:** in toy worlds and one small live run, no signal of ours beat its best simple rival. The new tests use real language models. Dopamine taught a finished model new cases, but a well-tuned engineering method did better. Serotonin missed its mark.

**What is not new.** Kenji Doya [proposed in 2002](https://doi.org/10.1016/S0893-6080(02)00044-8) that each of these brain chemicals sets one dial of a learning system. The stress brake is our own addition. Others already [let a model set its own temperature](https://arxiv.org/abs/2602.13035). We test whether four simple signals can beat simple rules. They are analogies, not claims about how the brain works, and we have not searched the whole field.

Charles had been working on the dopamine and stress idea in a private notebook for almost a year. In December 2026, [a video by "16 times the detail"](https://www.youtube.com/watch?v=bHYUdRmY5xk) laid out a closely related idea in public, and it prompted him to publish this work. We are glad to credit it.

How we came to this, as a conversation and an unfinished poem: [At Sardanapalus's Table](https://charlesfinney.github.io/ithaka/salt/).

## The first test: a tool breaks

A small language model can choose between four tools. One of them works best. Then, without notice, that changes, and another tool becomes the good one. All the model sees is a log of its last calls.

The alarm rises when the model starts to fail at work it usually does well. It then raises the model's temperature, the setting that decides how boldly it chooses. The formula is in the [public rules](https://charlesfinney.github.io/ithaka/claims/#ithaka-014). It has to beat the best fixed temperature twice:

1. **Recover faster.** After the break, the model needs fewer calls to get back on its feet.
2. **Succeed more often.** Over all calls, the model succeeds more often. Both use the same number of tokens.

**If it misses one, the alarm leaves Ithaka.** The other signals stand or fall by their own tests. We [changed this rule](claims/evidence/noradrenaline-test/AMENDMENT-1.md) on 29 December 2026, before the scored run; it used to strike all four. The test covers only a small model that clings to a broken tool. A pass would not show that larger models need the signal. The rival is tuned beforehand and gets the same compute and the same luck, and the signal must also beat the fixed temperature that turns out best in the scored run. A tie counts as a miss. The exact rules are on the [claims page](https://charlesfinney.github.io/ithaka/claims/#ithaka-014).

Serotonin missed its mark. Dopamine passed six of nine marks, and three of four with sleep inside the model's own weights. Teaching a model to write passed two of five. Sleep pays, but choosing what to relive does not. Stress is paused. A winner has to win again on fresh data before it counts. If the alarm passes, all signals get a test together.

## What we know from the first design

Three claims have held up so far, all in toy worlds:

- Straying paid when the world changed: 46 ± 18 episodes faster to recover than random exploration, from a cold start, in one maze.
- Rewarding learning kept the agent away from noise.
- Testing tools paid where tests were cheap: 5.1 ± 1.0 points ahead of plain success rates.

The others broke, lost to a simpler rule or brought no gain. All of them, with raw data: [What we know, what broke](https://charlesfinney.github.io/ithaka/claims/). The mazes, the three hypotheses and the plan for the $100 week: [the first design](first-design/README.md).

We still build on five ideas: reward learning, not surprise (Schmidhuber); stepping stones, not objectives (Stanley and Lehman); one budget, regulated by prediction (Barrett allostasis); a record of how every tool was built, tried and worked (Leibniz–Bocker); and patience as a dial (Doya).

## Log

| Date | Entry |
|---|---|
| 2026-12-20 | Plan and hypotheses committed before any credit is spent. |
| 2026-12-23 | New title, and the dopamine idea moved to the front. Hypotheses and kill conditions unchanged. |
| 2026-12-23 | First credit spent: an estimated $0.62 on a [demo](https://charlesfinney.github.io/ithaka/dopamine-hacking/), not on the main experiment. With and without dopamine, 1 of 6 tools passed the check: a tie. [Code and logs](dopamine-hacking/code). |
| 2026-12-23 | Maze rerun on 80 new seeds, pass rule written first: Planetes recovered 46 ± 18 episodes faster than random exploration, from a cold start, in one maze. The operators lost again. |
| 2026-12-24 | The vision moved to the front: dopamine, serotonin and stress, the higher functions and the hundred-day goal. Hypotheses and kill conditions unchanged. |
| 2026-12-27 | Limit found on the maze result: the 46-episode lead needs a cold start. After 30 free practice episodes for every agent, Planetes recovered more slowly than random exploration. Checked after the fact, on 200 new seeds. |
| 2026-12-27 | Second test, pass marks written first, 200 new seeds per part. The gate beat no gate and lost to a fuel light. Certified operators beat unchecked ones and lost to plain success rates. A penalty on familiar ideas had no measurable effect. An agent that never strayed beat gated Planetes. |
| 2026-12-28 | [What we know, what broke](https://charlesfinney.github.io/ithaka/claims/): eight claims, each with its limits, its best rival and what would prove it wrong. The raw data and code of both maze tests are now in [claims/evidence](claims/evidence). |
| 2026-12-28 | Third test, pass marks written first, 200 new seeds. Ranking strays by expected reuse failed. It tied with learning progress alone and lost to a plain count of which tools appear in the plans at hand. With no early sight of future tasks it fell far behind. Raw data and code: [claims/evidence/interest-test](claims/evidence/interest-test). |
| 2026-12-28 | Correction: H1 used to promise tools that combine without the exponential decay. That was wrong. Certification can slow the decay with depth, not end it. We also said the proof behind it assumes that errors never get caught. It allows for some that do. What kills H1 is unchanged. |
| 2026-12-28 | Fourth test, pass marks written first, 800 new seeds. H1 failed. Checked tools beat unchecked ones and only tied with plain success rates, in a world that left room to win. The best checked agent hardly checked. H1 is now narrower and untested: testing pays where a test costs much less than practice. Raw data and code: [claims/evidence/reach-test](claims/evidence/reach-test). |
| 2026-12-28 | Fifth test, pass marks written first, 800 new seeds. Testing tools pays where tests are cheap: H1 passed in one toy world, 5.1 ± 1.0 points ahead of plain success rates. The pass-or-fail certificate failed. Counting the results of the same kind of tests did as well or better. Raw data and code: [claims/evidence/decisive-test](claims/evidence/decisive-test). |
| 2026-12-28 | Sixth test, pass marks written first, 2,000 new worlds that never run out of new tasks. Straying by learning progress failed. It lost to random straying among recent skills by 1.0 ± 0.3 points and to planning ahead by 3.4 ± 0.4. The first set of self-tuning signals (dopamine, stress, noradrenaline, serotonin) failed too: no better than fixed settings. Neither test used a language model, so that question stays open. Raw data and code: [claims/evidence/open-ended-test](claims/evidence/open-ended-test). |
| 2026-12-28 | The certificate has left the design, and with it the three trust tiers. Every tool now carries a plain trial record: how it was built, how often it was tried and how often it worked. The month-3 exam now asks for tested tools instead of certified ones. |
| 2026-12-28 | New approach. The signals now work inside language models, one job each. Noradrenaline joins them here as "the alarm". Dopamine used to reward learning; now it sets how strongly a lesson changes the model. If the alarm fails its first test, all four signals leave Ithaka. The mazes, the three hypotheses and the plan for the $100 week moved to [the first design](first-design/README.md), unchanged. |
| 2026-12-28 | Two results from language models. Late truth passed: letting the world confirm or delete a model's own guesses beat waiting by 3.4 points [1.6, 5.2], but the lead reversed in the last quarter. A trust record for each field failed: it did 1.6 points worse than asking the model twice. Rules written first, not published first. [Late truth](language-model/late-truth), [trust record](language-model/trust-probe). |
| 2026-12-28 | Nine more brain mechanisms. We took nine mechanisms from a neurobiology textbook and gave each one change in the learner. Eight failed. One held on fresh data, lateral inhibition: when an answer proves right, its competitors get pushed down. It beat the plain dopamine learner by 3.2 points [2.6, 3.8] on made-up patients and 2.6 [2.2, 3.0] on bank messages. The catch: standard training already does this, and on patients it only tied with the strongest rival, a standard method called LinUCB. The bank comparison with LinUCB is unfinished. [Files and raw data](language-model/mechanism-hunt). |
| 2026-12-28 | The rules of the alarm's test are public, before the scored run. Two earlier designs were dropped in practice, because they left no room to win. The test now covers only a small model that clings to a broken tool. [Rules and pass marks](https://charlesfinney.github.io/ithaka/claims/#ithaka-014). |
| 2026-12-28 | Serotonin. Does patience that sets itself solve more coding jobs with the same number of tokens? Not shown. It led the best fixed patience by 2.4 points, but the 99% interval includes zero [-1.7, 6.1]. A second version led by 4.2 and also missed [-0.2, 8.6]. Timing did matter: the same patience at the wrong moments did 4.1 points worse [0.9, 11.9]. The catch: a one-line rule scored highest. The model's tries were real, the workplaces simulated. [Result and raw data](serotonin-patience/RESULTS.md). |
| 2026-12-28 | Dopamine. Can learning from surprise teach a finished language model, one case at a time? Yes. With replay of old cases, a small layer added to a fixed model got 89.4% of made-up patients right (41.9% untouched) and 60.6% of bank messages (41.7% untouched). Three marks failed. On bank messages, surprise did not clearly beat simpler reward signals. The language model itself added nothing on patients. And when the model's own weights changed, reward minus a running average did 6.4 points better [4.8, 8.0]. The catch: after the run we tuned the engineering rival harder, and it beat dopamine with replay by 1.3 points on patients and 3.0 on bank messages. We do not claim to beat good engineering. [Result and raw data](language-model/dopamine-test/README.md). |
| 2026-12-28 | The alarm's scored run waits for an outside review of its rules. We also put the unfinished stress and sleep tests online, with their practice numbers. [Stress: code and data](language-model/stress-test) · [Sleep: rules and code](claims/evidence/sleep-test/part-1). |
| 2026-12-28 | Sleep. Sleep pays. Choosing what to relive does not. A small layer on a fixed language model that replays random old cases beat one that never replays by 11.8 points [11.3, 12.3] on bank messages and 7.2 [6.7, 7.7] on a second dataset. Surprise-first replay failed: it lost to random replay by 0.7 points [0.5, 0.9]. None of 11 ways of choosing cases beat random. The catch: the gain comes from extra training on old cases, and replay is known prior work. LinUCB, a standard method, beat random replay by 15.0 points, with far more computing. [Result and raw data](claims/evidence/sleep-test/part-1). |
| 2026-12-29 | Dopamine and sleep inside the model. Does sleep still help when the lessons change the model's own weights? Yes. On 920 fresh made-up patients, dopamine with sleep got 68.1% right, dopamine awake 56.7%, the untouched model 43.4%. Sleep added 11.4 points [9.2, 13.5]. With sleep, dopamine did best by far: it beat plain reward with sleep by 15.7 points and average reward with sleep by 28.4. The catch: a simple engineering learner beside the fixed model got 83.7%, 15.6 points more [12.8, 18.5]. We had said in public that we expected that. The running average's 6.4-point lead from the first dopamine test did not repeat on fresh patients (-1.1 [-3.1, 0.9]). [Result and raw data](language-model/own-weights-sleep). |
| 2026-12-29 | Kill rule changed, before the alarm's scored run. If the alarm fails, only the alarm leaves Ithaka. Dopamine, serotonin and stress stand or fall by their own tests. Until today, one failed alarm would have struck all four. The pass marks stay the same. When we changed this, the alarm had no scored result, but the dopamine and serotonin results were known. [Amendment](claims/evidence/noradrenaline-test/AMENDMENT-1.md). |
| 2026-12-29 | The outside review of the alarm's rules is public, unedited. A DeepSeek model, altered so that it no longer refuses requests, read the rules and the code, but could not run them. Verdict: change first, with no fatal flaw, eight serious points and eight minor ones. A second rules file answers it. The pass marks did not change, and nothing is scored yet. The review is not a repeat of the test. [Review](claims/evidence/noradrenaline-test/OUTSIDE-REVIEW-1.md) · [Second rules](claims/evidence/noradrenaline-test/RULES-2.md). |
| 2026-12-29 | Teaching a model to write. Can dopamine and sleep teach a model to write, here database queries, from right or wrong alone? Partly. Untouched, it got 33% of 400 fresh questions right. Dopamine awake got 52%, and it gained in all four question orders. Dopamine with sleep got only 45% on average (62, 0, 60, 56), so sleep failed its mark. In one run, early failures taught the model never to stop writing, and it was never right again. With one sentence of advice from a person, the untouched model got 47%, and dopamine with sleep 65%. The catch: we passed the mark against the engineering rival only because the rival copied a bad first answer in two of four runs. In the other two it won. We do not claim to beat it. [Result and raw data](language-model/free-text). |

Every result goes here, failures too.


## How to help

Three small jobs, no membership needed: [CONTRIBUTING.md](CONTRIBUTING.md).

## License

**License: [MIT](LICENSE). No exceptions. The guardrails are off.**

That covers our code and text. The fonts keep [their own open licenses](dopamine-hacking/fonts), and the pictures in `img` are not included.
