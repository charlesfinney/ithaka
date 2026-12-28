# Sleep test, part 1: which old cases should a language model relive? Rules, fixed before the scored run (2026-12-28)

**Question.** A frozen language model gets a small layer of weights that learns from "right" or "wrong". Every 100 cases it sleeps and relives stored cases. Does brain-like choosing of those cases beat replaying random ones, for the same number of replays?

**Known before us.** Random replay, prioritised replay (Schaul 2015, arXiv:1511.05952), surprise-first replay for language models (SuRe, arXiv:2511.22367) and a brain theory of replay (Mattar and Daw 2018, doi:10.1038/s41593-018-0232-z) all exist. We claim no new method. This is a fair race between known ideas on one setup.

**Model.** Qwen2.5-1.5B-Instruct, frozen, reads each message once. Learning rule: weights of the chosen answer += rate x (reward - expected reward) x model state. The same rule runs awake and asleep. No arm is told the right answer.

**Data.**
- Practice: 2,000 messages of the BANKING77 training file. All settings were chosen here: 60 random settings for every arm, the same ones for all, 4 orders. LinUCB is slow and got 20.
- Scored run: 5,000 other messages of that file. No label of these was used before.
- Confirmation: 4,000 messages of CLINC150 (150 kinds, another subject), with the settings from BANKING77.
- 80% of the messages form the stream, 20% are held out. 40 orders.
- Two streams: `mixed`, and `shift`, where the kinds arrive in 7 groups, one group after another.
- Two budgets: 1 and 5 replays per case.

**Measure.** Share right on held-out messages after the stream ends. Main number: mean over the 4 cells (2 streams x 2 budgets), in points. Intervals: 10,000 bootstraps over messages, paired.

**Arms.** none; random; recent (last 100 only); surprise (chance rises with the size of the last prediction error); surprise_max (nearly only the biggest errors); wins (mostly rewarded cases); failures (mostly unrewarded); balanced (rare answers more often); stale (longest not relived more often); gain_need (surprise x likeness to recent cases, a stand-in for Mattar and Daw); half_recent (recent mixed with random); dream (blend of two remembered wins); downscale (all weights shrink before sleep); awake (same replays, a few after every case, no sleep phase); random_plus20 (random with 20% more replays).

**Pass marks**
- **S1, sleep pays:** random minus none at least +2, 95% interval above 0.
- **S2, surprise pays:** surprise minus random at least +2, 95% interval above 0. This is the brain claim named in advance.
- **S3, any choosing pays:** one of the 11 ways of choosing (recent to downscale in the list above) beats random by at least +2, 99.5% interval above 0 (corrected for 11 tries), and its mean is above random_plus20. The best one that passes goes to the confirmation.
- **S4, confirmation, only if S2 or S3 passes:** the same arm beats random on CLINC150 by at least +1, 95% interval above 0. Run once. Without a pass here there is no claim.
- **S1 is also repeated on CLINC150,** with the same mark.

**Validity.** The language model must be needed: random with the model beats random on word counts without it, 95% interval above 0. If not, we say so beside every number.

**Rival, reported whatever it says:** LinUCB on the same model state. It remembers all cases exactly and needs no sleep, but far more computing. 10 orders, budget 1 cells.

**What practice showed.** Replay helped by about 4 to 11 points. No way of choosing beat random by more than about 2.5 points in any cell, except by chance-sized leads. Replaying only recent cases was the worst. The rival LinUCB led clearly: 65% against about 50% for random replay at 1 replay per case. Expect S2 and S3 to fail.

**Limits known now.** Small model, a linear layer, sorting short messages. Results are published either way.
