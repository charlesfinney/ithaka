# Sleep test, part 1: relive anything, and don't be clever about it (2026-12-28)

**Sleep pays. Choosing what to relive does not.** A language model's learning layer that replays random old cases every 100 cases gets 11.8 points more new messages right than one that never replays. None of 11 ways of choosing the cases, surprise included, beat random replay.

Rules and settings were public before the run ([RULES.md](RULES.md), pull request 36). One scored run, 40 orders, no cost.

| Rule | Comparison | Points | Needed | Verdict |
|---|---|---|---|---|
| S1 | random replay minus no replay | +11.8 [11.3, 12.3] | +2 | **Passed** |
| S1 again, CLINC150 | random replay minus no replay | +7.2 [6.7, 7.7] | +2 | **Passed** |
| S2 | surprise minus random | -0.7 [-0.9, -0.5] | +2 | **Failed** |
| S3 | best of 11 ways (longest not relived) minus random | +0.1 [-0.2, 0.5] | +2 | **Failed** |
| S4 | confirmation of a winner | | | Not run: no winner |
| Validity | with the language model minus word counts | +7.2 [6.0, 8.3] | above 0 | Valid |

95% intervals, 99.5% for S3.

## All ways of choosing, against random replay

| What it relives | Points | 99.5% interval |
|---|---|---|
| Longest not relived | +0.1 | -0.2 to 0.5 |
| Rare answers more often | +0.1 | -0.2 to 0.4 |
| Dreams: blends of two remembered wins | 0.0 | -0.3 to 0.3 |
| Mostly wins | -0.2 | -0.5 to 0.1 |
| Surprising cases more often | -0.7 | -1.0 to -0.3 |
| Surprise x likeness to recent cases | -1.4 | -1.7 to -1.1 |
| Random, and all weights shrink before sleep | -1.8 | -2.1 to -1.4 |
| Half recent, half random | -2.0 | -2.4 to -1.7 |
| Mostly failures | -2.3 | -2.6 to -1.9 |
| Nearly only the biggest surprises | -8.4 | -9.1 to -7.8 |
| Only the last 100 cases | -11.7 | -12.4 to -11.0 |

Two more comparisons with random replay, 95% intervals:
- 20% more random replays: +0.9 [0.7, 1.1]. More replay beat every clever choice.
- The same replays a few at a time after every case, without a sleep phase: -0.8 [-1.0, -0.6]. A separate sleep phase helps a little.

**The rival wins.** LinUCB, a standard method that remembers every case exactly, beats random replay by 15.0 points [14.2, 15.8] at 1 replay per case. It needs far more computing.

## Red team
1. "S1 only shows that more training helps." Holds. The arm without replay does fewer updates. S1 says that reliving old cases is worth its compute here, not that sleep has a special power. The small lead over replay while awake is the only sign of that.
2. "Surprise needs a harder problem." Open. This layer is linear and the messages are short. Surprise may pay where replay changes the model's own deep weights, or where most cases teach nothing.
3. "Your surprise rule was badly tuned." Weak. Every arm got the same 60 settings on practice data, and surprise could choose how strongly to follow its signal.
4. The intervals cover the choice of messages. They do not cover other models, tasks or settings.

## Notes
- After S2 and S3 failed, the rules left only S1 for CLINC150. `confirm.py` was written after the BANKING77 result and runs just those two arms.
- The first reading of the BANKING77 messages was stopped before it saved anything and repeated later. No result was seen before the scored run.

Rerun: `embed.py bank-scored 4`, `embed.py clinc 4`, `score.py bank-scored STREAM BUDGET` for the 4 cells, `analyze.py bank-scored`, `confirm.py`. Raw right-or-wrong data for every message and order: `raw/`.
