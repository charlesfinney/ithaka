# Trust probe (2026-12-28): when should you trust a language model's verdict?

**Two of three pass marks failed.** A record of past results per domain did not beat the model's own signal. The own signal, two independent looks, worked. It still missed one error in six at full certainty.
Data: JudgeBench (ScalerLab, arXiv:2410.12784, commit e2c52c2), verdicts recorded by its authors in 2024. No model was called. Rules: `RULES.md`, written before any score was computed, not registered publicly.

| Rule (main set: 11 models, 350 answer pairs, n = 50) | Result, points | Needed | Verdict |
|---|---|---|---|
| P1 record per domain + own signal, minus own signal alone | -1.6 [-3.8, -1.5] | +3 | Failed |
| P2 own signal minus trusting at random | +7.8 [6.3, 9.3] | +3 | Passed |
| P3 own family's answers minus other family's | -3.5 [-7.4, 0.3] | below 0, whole interval | Failed (right direction, not clear) |

Share right in the trusted half: random 66.5%, own signal 74.3%, domain record alone 68.2%, both 72.8%. With 150 past outcomes "both" only draws level (74.4 v 74.3).
Second set (5 models, 270 pairs): own signal +5.5 [2.9, 8.2]; both minus own -2.8 [-5.2, -1.3].

Certain and wrong (both looks agree at full strength): 17.0% of 1,011 verdicts, 27.9% of 290 in the second set. Range in the main set 3.1% (o1-preview) to 35.9% (Gemini 1.5 Flash). Added after the run.

## After the run, exploratory (`posthoc.txt`)
A second look by the same model with the answers swapped beat its stated strength (+3.4 +- 1.7). A look by any other model did a little better than that on the main set (+1.3 +- 0.8) and not on the second (-0.7 +- 1.4).

## Caveats
- Old models, one benchmark, four coarse domains. A domain record may pay with finer domains, more outcomes or bigger differences between domains.
- The bootstrap repeats items, which weakens the learned contenders. So the P1 interval sits off-centre around its point value. The verdict does not depend on it.
- Rules file said to group by `original_id`; that field is empty for some items, so the code groups by question text. Changed before any score was seen.

Rerun: `python3 probe.py PATH_TO_JUDGEBENCH 1000` (about 2 minutes), `python3 posthoc.py PATH_TO_JUDGEBENCH`.
