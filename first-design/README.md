# The first design

**This is an archive.** It keeps the text of the main README as it stood on 28 December 2026: the maze tests, the three hypotheses with what would kill them, and the $100 week. Ithaka now works on [signals inside language models](../README.md). The [log](../README.md#log) continues there.

## The idea

Today's AI waits for a prompt. Ithaka is built to want to know.

Brains don't run on prediction alone. Dopamine helps them learn when things turn out better than expected. Serotonin seems to help them wait. Stress warns them when the cost gets too high. Ithaka turns all three into signals it can compute:

| Signal | Says | What it does in Ithaka |
|---|---|---|
| **Dopamine** | Go | Rises when a search teaches more than expected, and pulls the system further that way |
| **Serotonin** | Wait | Sets patience: how long a search may run before it has to pay off |
| **Stress** | Come home | Watches one computing budget and ends the search before it overdraws |

It trusts each tool it brings home only as far as its record goes. Three higher functions grow on top: **self-knowledge** (how wide its own ignorance runs), **planning** (which searches to fund) and **invention** (joining small tested tools into larger ones nobody showed it).

**Where this is going:** one hundred days alone in a world it has never seen. It comes home with tools it invented, and they solve problems twice as deep as any we showed it.

**Where we stand:** from a cold start, straying beat random exploration in one small maze. The dopamine signal tied in its first live test. In a second test, the stress signal cut breakdowns from 30 to 16 in 300 days, but a plain fuel light did slightly better. Longer patience has not helped yet, learning progress lost to simpler rules as a guide to where to stray, and the higher functions are untested. The signals are analogies, not claims about how the brain works, and linking dopamine to machine learning is not new. Our bet is the combination: reward for learning, straying like salmon, and trusting a tool only as far as its record goes.

**Closest work.** [CHASE](https://arxiv.org/abs/2611.34416) (2026) weighs a robot's curiosity against cost under a budget and keeps only validated skills. The [Artificial Agency Program](https://arxiv.org/abs/2602.24100) (2026) proposes learning progress minus compute cost. Neither combines learning progress, a certified error bound and a test at unseen depth. This covers the papers we have found, not the whole field.

Charles had been working on the dopamine and stress idea in a private notebook for almost a year. In December 2026, [a video by "16 times the detail"](https://www.youtube.com/watch?v=bHYUdRmY5xk) laid out a closely related idea in public, and it prompted him to publish this work. We are glad to credit it.

## The question

Give a model a fixed budget it has to live on. Let it stray into distant fields hunting analogies. Let it come home with tools that hold up in trials. Then stack those tools on problems deeper than any it has seen.

Does it still collapse with depth?

## Why it should collapse

Transformers mostly solve multi-step problems by recalling and stitching together pieces of solutions they have already seen. Dziri et al. (2023, *Faith and Fate*) call this linearized subgraph matching. Accuracy falls off exponentially as problems get deeper.

Two numbers set how fast it falls: how often a step fails, and how often an error gets caught. Ithaka works on both. Neither change escapes the proof: while any error remains, accuracy still falls with depth, but more slowly.

- **Tested tools** lower the error per step. The system tries each tool on fresh tasks. Every tool carries a trial record: how it was built, how often it was tried and how often it worked.
- **Coming home early** should raise the chance of catching an error. We have not shown this yet. When the certified prediction interval gets wide, the system stops straying and returns before the error compounds.

The width of that interval is what we call *diffusivity*. It prices every input against one compute budget: narrow means use a tool you trust (Nostos, homing), moderate means fund a stray (Planetes), extreme means stop.

## Hypotheses

- **H0: the budget is a stopping rule.** A measured compute budget, priced by certified diffusivity, ends strays that stop paying and avoids noise traps without hand-tuned thresholds.
- **H1: deeper reach.** Where a test costs much less than practice, a system that spends part of its budget on testing its tools solves deeper problems at equal compute. The first version claimed this at any price. It failed: checked tools only tied with plain success rates. The narrower version passed its first test, in one toy world. The tests earned the lead. The pass-or-fail certificate added nothing and has left the design.
- **H2: bet-hedging.** Straying that looks wasteful before the world changes holds a foothold after it.

## What we already know: one small maze, run twice

A 15-by-15 grid. At episode 150 of 300 a wall blocks the habitual route. A second condition adds a noisy-TV alcove (pure randomness, the classic curiosity trap). A 20-seed pilot could not tell Planetes from random exploration, so we wrote down a pass rule and ran the same code once on 80 new seeds.

| Result | Verdict |
|---|---|
| Planetes recovered **46 ± 18 episodes faster** than random exploration (ε-greedy), the pass rule, and 52 ± 18 faster than greedy, from a cold start, in one maze. Price before the shift: 0.05 ± 0.06 in performance | H2 supported in this maze, from a cold start |
| Plain curiosity spent **93–98%** of its time at the noisy TV. Planetes spent **under 1%** | Learning progress beats the trap |
| In this maze, the overload gate did no useful work. With it switched off, Planetes still avoided the TV (pilot only, not rerun) | **Falsified as built** |
| In this maze, operators added nothing. The agent's own map plus search beat both operator composers at every depth | **Falsified as built** |

Ranges are 95% confidence intervals. Curiosity recovered in more of the clean runs than Planetes, 64% against 55%, but later and with less reward. In the pilot, the gap to ε-greedy was 31 ± 44 episodes, not significant.

Scope: one deterministic tabular world, one implementation, 80 seeds in the rerun. The pass rule was written before the rerun but not published first. The lead needs a cold start: in a later check on 200 new seeds, every agent first got 30 free practice episodes, and Planetes then recovered 7.8 ± 3.7 episodes more slowly than random exploration. The maze killed two parts of our own design. We report that.

## The second test: a budget that can run dry, and doors that change

The gate got a world where every step costs energy and an empty reserve ends the day and costs three more. The operators got a new layout of rooms, keys and doors for every task, with practice up to depth 3 and tests up to depth 8. We wrote the pass marks first and ran each part once, on 200 new seeds.

| Result | Verdict |
|---|---|
| The gate cut breakdowns from 30 to 16 in 300 days and raised reward by **48.0 ± 6.0** over no gate | Passed |
| A fuel light ("do not stray below 90% of a full reserve") earned **5.7 ± 2.3 more** than the gate | **Lost to a simpler rule** |
| An agent that never strayed earned **19.1 ± 2.8 more** than Planetes with the gate | **Straying did not pay here** |
| Certified operators beat unchecked ones at depth 6 to 8, by 0.148 ± 0.026 in success rate, and a simple frequency library by 0.079 ± 0.025 | Passed |
| Plain success-rate estimates beat certified operators by 0.096 ± 0.018. Choosing one step at a time beat them by 0.099 ± 0.022 | **Lost to simpler rules** |
| A penalty on familiar ideas changed nothing we could measure: -0.011 ± 0.037 | **No effect** |

Ranges are 99% confidence intervals. At depth 8, certified operators solved 79% of tasks, unchecked ones 61%, and success-rate estimates 89%.

Scope: toy worlds, one implementation, pass marks written before the run but not published first. The frequency library is a stand-in for real library learning. The agent's own map ties with certified operators once its settings are fixed. One step at a time matched a planner that knew the true odds, so this world tested trust in operators, not composition.

## The $100 week

Funded by $100 of inference credit on [Lyber](https://lyber.ai), from Dr. J's giveaway.

- **Models.** DeepSeek V4.1 Flash, Kimi K3.1 Pro and Qwen4 35B A3B. Each gets an equal share of the dollars.
- **Task.** Each model proposes tools as short programs. Execution checks them. Only checked tools enter the library. The library is then tested on problems deeper than anything used to build it.
- **Score.** Checked tools gained per dollar, plus accuracy at depths no model was given.
- **What kills H1.** If, where a test costs a third of an average stray or less, the testing system does not beat plain success rates on tasks of six to eight steps, H1 is refuted.
