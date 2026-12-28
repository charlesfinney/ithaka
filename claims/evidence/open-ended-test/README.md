# Maze test 6, the deciding test: learning-driven straying in a world that never runs out of new tasks (2026-12-28)

The frozen files call this test number 5; another test took that number the same day.

**FAIL on all three rules.** Learning-driven straying lost to random straying and to planning for expected needs. The self-tuning brain chemistry agent failed its own test too.
Rules were fixed before the scored run and not registered publicly. 2,000 fresh worlds (seeds 7000-8999), run once. Measure: share of brand-new kinds of tasks solved the moment they arrive, eras 31-60. 99% intervals of same-world differences, in points.

## Verdicts
| Rule | Comparison | Points | Needed | Verdict |
|---|---|---|---|---|
| D1 | learning-driven minus random straying | -1.0 +- 0.3 | above +5 | Failed |
| D2 | learning-driven minus planner | -3.4 +- 0.4 | above +5 | Failed |
| D3 | same, last quarter: random / planner | -1.1 +- 0.3 / -3.6 +- 0.4 | above 0 | Failed |
| C1 | chemistry minus best fixed settings | -0.1 +- 0.2 | above +2 | Failed |
| C2 | chemistry minus spare time only / random / least-tried-first | +9.9 +- 0.9 / -0.7 +- 0.3 / -1.3 +- 0.3 | all above 0 | Failed |

| Agent | New kinds solved on arrival | All current tasks, whole era |
|---|---|---|
| Spare time only, no sense of direction (`none`) | 6.8% | 54.1% |
| Learning-driven | 16.3% | 52.4% |
| Chemistry | 16.7% | 58.0% |
| Learning-driven, with patience (`fixed`) | 16.8% | 53.8% |
| Random among recent, unmastered skills | 17.3% | 53.6% |
| Least-tried-first (`count`) | 17.9% | 55.2% |
| Planner | 19.7% | 59.6% |
| Perfect view of its own progress (`ideal`) | 22.0% | 58.7% |
| Perfect foresight | 31.2% | 62.8% |

Could it have passed? Yes: foresight led the tuned rivals by 13.9 and 11.5 points, more than the 10-point bar.
`none` strays only when everyday work is done, and then blindly. `plain` random straying was tuned to a forced share of zero and so became the same agent.

## Why it failed
1. **Progress is hard to see.** The agent reads it from wins and losses, and needs many tries. With a perfect view it would gain 5.7 +- 0.5 points.
2. **Progress is not usefulness.** Even with the perfect view it led the planner by only 2.2 +- 0.3, and spent 29% of its strays on trivia.
3. **The past was a better guide than expected.** In the third of worlds where the future resembled the past least, the planner still led by 2.6 +- 0.5. Test 3's finding, that planning is worth no more than staying home, does not generalise.
No third of any of the nine dials gave the learning-driven agent a lead over the planner. Best against random: +0.6 +- 0.6 where compute was ample.

## The chemistry agent
Its four signals changed almost nothing: switching off any one moved the score by 0.1 points or less; switching all off, 0.1 +- 0.1 (added after the run). Practice tuning picked a version with the slow self-tuning loop switched off, so that part was tested only in practice, where the best version with it scored 0.2 points lower. It did 4.2 points better than `fixed` on everyday work, but the ablations trace that to its base settings, not to the signals.

## What did hold
- Straying pays when there is spare compute. Two plain rules, stay with recent skills and skip what you master, lifted new tasks solved from 6.8% to 17.3%.
- How much to wander: no agent gained clearly from a forced share. For random and learning-driven straying, more was worse. Only spare compute was worth straying with (`raw/sweep.jsonl.gz`).
- The best agent plans first and strays at random when nothing is worth planning.

## Red team
1. **"The rivals got better rules."** Partly right. Random straying could stick to recent, unmastered skills; the learning-driven agent could do so only in its random share. Repaired after the run, retuned, 1,000 fresh worlds: +0.1 +- 0.2 against random, -2.4 +- 0.4 against the planner. Still a fail (`posthoc.txt`).
2. **"D1 depends on a strong random rival."** Right. Against plain random straying the agent leads by 9.6 +- 0.9. D2 and D3 fail either way.
3. **"The test changed twice during practice."** Right, and disclosed in RULES.md. Version 1 gave the planner a head start; version 2 left no room to win. Pass marks never changed. The learning-driven agent led neither rival by a clear margin in any version.
4. **"Toy world, one author."** Right. Learning follows formulas, not trained networks, and everyday work knows the prerequisites of current tasks. The result says nothing direct about language models.

## Tier
OE-1: the agent chose what to practise. The world named the skills and set the tasks. Nobody invented tools or tasks here.

Rerun: `python3 run.py 7000 8999 OUT; python3 analyze.py OUT raw/sweep.jsonl; python3 posthoc.py`. Seeds 7000-7015 reproduce exactly. World family follows the strategic student problem (Lopes and Oudeyer, 2012, cited from memory, not re-read). OMNI (Zhang et al., arXiv:2306.01711) already pairs learning progress with a model of what people find interesting, because progress alone chases dull tasks; also from memory.
