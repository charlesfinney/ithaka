# Trust probe: rules, written before any score was computed (2026-12-28)

Question: when should you trust a language model's verdict? Ask the model (its own signal), or keep a record of how its past verdicts turned out in each domain (outcomes)?

Data: JudgeBench (ScalerLab, arXiv:2410.12784, commit e2c52c2). Verdicts were recorded by its authors. Each verdict says which of two answers is correct; the truth is known. Before writing this I looked only at field names, item counts and one verdict.

Main set: the 11 general chat models run with the "arena_hard" prompt on the 350 GPT-4o answer pairs. Second set: the 5 such models on the 270 Claude 3.5 Sonnet pairs.
Domains: knowledge (mmlu-pro), maths, reasoning, coding.
Verdict: sum of two games with the answers swapped, each -2..+2. Sign = choice, size 0..4 = the model's own signal. No choice (0) counts as half right.
Items that share an original question stay on one side of every split.

Contenders, all choosing the half of new verdicts to trust, after n past outcomes:
- own: size of the verdict
- domain: past share correct per domain, shrunk to the overall share with weight 4
- both: ridge logistic regression on size and domain (penalty 1)
Score: share correct in the trusted half. Ties are averaged. 200 random splits. Intervals: 95%, 1,000 bootstraps over original questions (20 splits each).

Pass marks (main set, mean over models, n = 50):
- P1 Outcomes pay: both minus own at least +3 points, interval above 0.
- P2 Own signal helps: own minus trusting at random at least +3 points, interval above 0.
- P3 Outside judge: GPT-4o and Claude 3.5 Sonnet each judge both answer sets. (own-family accuracy minus other-family accuracy, averaged so that judge skill and set difficulty cancel) below 0, interval below 0.
No verdict on: n = 10, 25, 100, 150; second set; single models.
