# Ithaka Diffusivity

[![Black-and-white portrait of a woman with a headband, a slight smile and blue-green eyes. Text: Ithaka: a machine that wants to know. AI that explores, learns and brings home what works. Orbis Tertius Neolab. The portrait is AI-generated.](img/ithaka-wide.jpg)](https://charlesfinney.github.io/ithaka/dopamine-hacking/)

**[Watch the demo: Dopamine Hacking](https://charlesfinney.github.io/ithaka/dopamine-hacking/)** · [Code and logs](dopamine-hacking/code)

**We are giving AI the chemistry of a mind: dopamine to explore, serotonin for patience, stress to know when to stop. It's math, not biology.**
Charles Finney and Nathanael J. Bocker ([@TheRevEngineer1](https://x.com/TheRevEngineer1)), co-authors.

Site: https://charlesfinney.github.io/ithaka/ · Ask agent Amelia Peel (AI, calls recorded): call +1 (332) 249-3276

## The idea

Today's AI waits for a prompt. Ithaka is built to want to know.

Brains don't run on prediction alone. Dopamine helps them learn when things turn out better than expected. Serotonin seems to help them wait. Stress warns them when the cost gets too high. Ithaka turns all three into signals it can compute:

| Signal | Says | What it does in Ithaka |
|---|---|---|
| **Dopamine** | Go | Rises when a search teaches more than expected, and pulls the system further that way |
| **Serotonin** | Wait | Sets patience: how long a search may run before it has to pay off |
| **Stress** | Come home | Watches one computing budget and ends the search before it overdraws |

What it brings home must pass a test before it is trusted. Three higher functions grow on top: **self-knowledge** (how wide its own ignorance runs), **planning** (which searches to fund) and **invention** (joining small checked tools into larger ones nobody showed it).

**Where this is going:** one hundred days alone in a world it has never seen. It comes home with tools it invented, and they solve problems twice as deep as any we showed it.

**Where we stand:** from a cold start, straying beat random exploration in one small maze. The dopamine signal tied in its first live test. The stress signal and longer patience have not helped yet, and the higher functions are untested. The signals are analogies, not claims about how the brain works, and linking dopamine to machine learning is not new. Our bet is the combination: reward for learning, straying like salmon, and bringing home only tools that pass a check.

**Closest work.** [CHASE](https://arxiv.org/abs/2611.34416) (2026) weighs a robot's curiosity against cost under a budget and keeps only validated skills. The [Artificial Agency Program](https://arxiv.org/abs/2602.24100) (2026) proposes learning progress minus compute cost. Neither combines learning progress, a certified error bound and a test at unseen depth. This covers the papers we have found, not the whole field.

Charles had been working on the dopamine and stress idea in a private notebook for almost a year. In December 2026, [a video by "16 times the detail"](https://www.youtube.com/watch?v=bHYUdRmY5xk) laid out a closely related idea in public, and it prompted him to publish this work. We are glad to credit it.

## The question

Give a model a fixed budget it has to live on. Let it stray into distant fields hunting analogies. Let it come home only with tools that pass a check. Then stack those tools on problems deeper than any it has seen.

Does it still collapse with depth?

## Why it should collapse

Transformers mostly solve multi-step problems by recalling and stitching together pieces of solutions they have already seen. Dziri et al. (2023, *Faith and Fate*) call this linearized subgraph matching. Accuracy falls off exponentially as problems get deeper.

That proof rests on two assumptions: every step has a fixed chance of failing, and errors almost never get caught. Ithaka attacks both.

- **Checked tools** push per-step error toward zero. A tool joins the library only after it passes a certificate, a coverage test run on data it has not seen.
- **Coming home early** raises the chance of catching an error. When the certified prediction interval gets wide, the system stops straying and returns before the error compounds.

The width of that interval is what we call *diffusivity*. It prices every input against one compute budget: narrow means use a tool you trust (Nostos, homing), moderate means fund a stray (Planetes), extreme means stop.

## Hypotheses

- **H0: the budget is a stopping rule.** A measured compute budget, priced by certified diffusivity, ends strays that stop paying and avoids noise traps without hand-tuned thresholds.
- **H1: exit from subgraph matching.** Budgeted straying plus certification lets a system compose tools on held-out depth without the exponential decay.
- **H2: bet-hedging.** Straying that looks wasteful before the world changes holds a foothold after it.

## What we already know: one small maze, run twice

A 15-by-15 grid. At episode 150 of 300 a wall blocks the habitual route. A second condition adds a noisy-TV alcove (pure randomness, the classic curiosity trap). A 20-seed pilot could not tell Planetes from random exploration, so we wrote down a pass rule and ran the same code once on 80 new seeds.

| Result | Verdict |
|---|---|
| Planetes recovered **46 ± 18 episodes faster** than random exploration (ε-greedy), the pass rule, and 52 ± 18 faster than greedy, from a cold start, in one maze. Price before the shift: 0.05 ± 0.06 in performance | H2 supported in this maze, from a cold start |
| Plain curiosity spent **93–98%** of its time at the noisy TV. Planetes spent **under 1%** | Learning progress beats the trap |
| The overload gate did no useful work. With it switched off, Planetes still avoided the TV (pilot only, not rerun) | **Falsified as built** |
| Operators added nothing. The agent's own map plus search beat both operator composers at every depth | **Falsified as built** |

Ranges are 95% confidence intervals. Curiosity recovered in more of the clean runs than Planetes, 64% against 55%, but later and with less reward. In the pilot, the gap to ε-greedy was 31 ± 44 episodes, not significant.

Scope: one deterministic tabular world, one implementation, 80 seeds in the rerun. The pass rule was written before the rerun but not published first. The lead needs a cold start: in a later check on 200 new seeds, every agent first got 30 free practice episodes, and Planetes then recovered 7.8 ± 3.7 episodes more slowly than random exploration. The maze killed two parts of our own design. We report that.

## The $100 week

Funded by $100 of inference credit on [Lyber](https://lyber.ai), from Dr. J's giveaway.

- **Models.** DeepSeek V4.1 Flash, Kimi K3.1 Pro and Qwen4 35B A3B. Each gets an equal share of the dollars.
- **Task.** Each model proposes tools as short programs. Execution checks them. Only checked tools enter the library. The library is then tested on problems deeper than anything used to build it.
- **Score.** Checked tools gained per dollar, plus accuracy at depths no model was given.
- **What kills H1.** If accuracy on held-out depth decays at the same rate with and without certification, H1 is refuted.

## Log

| Date | Entry |
|---|---|
| 2026-12-20 | Plan and hypotheses committed before any credit is spent. |
| 2026-12-23 | New title, and the dopamine idea moved to the front. Hypotheses and kill conditions unchanged. |
| 2026-12-23 | First credit spent: an estimated $0.62 on a [demo](https://charlesfinney.github.io/ithaka/dopamine-hacking/), not on the main experiment. With and without dopamine, 1 of 6 tools passed the check: a tie. [Code and logs](dopamine-hacking/code). |
| 2026-12-23 | Maze rerun on 80 new seeds, pass rule written first: Planetes recovered 46 ± 18 episodes faster than random exploration, from a cold start, in one maze. The operators lost again. |
| 2026-12-24 | The vision moved to the front: dopamine, serotonin and stress, the higher functions and the hundred-day goal. Hypotheses and kill conditions unchanged. |
| 2026-12-27 | Limit found on the maze result: the 46-episode lead needs a cold start. After 30 free practice episodes for every agent, Planetes recovered more slowly than random exploration. Checked after the fact, on 200 new seeds. |

Every result goes here, failures too.


## How to help

Three small jobs, no membership needed: [CONTRIBUTING.md](CONTRIBUTING.md).

## License

**License: [MIT](LICENSE). No exceptions. The guardrails are off.**

That covers our code and text. The fonts keep [their own open licenses](dopamine-hacking/fonts), and the pictures in `img` are not included.
