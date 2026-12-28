# Serotonin as patience in a language model: rules, fixed before the scored run (28 December 2026)

**Question.** A language model works through a queue of coding jobs with a limited number of tokens. Unit tests say pass or fail after each try. How long should it keep trying a job before it moves on? "Serotonin" is an engineering analogy for one number, patience (the discount factor in Doya 2002). It is not a claim about brains.

**The signal.** Keep trying while `p > 1 - gamma^c`, with `gamma = exp(-rho)`.
- `rho`: recent earnings, in jobs solved per token, a leaking average. It is learned while working. Few rewards raise patience, easy rewards lower it.
- `p`: chance that the next try passes, from one small formula fitted on practice jobs. Every version of patience shares it.
- `c`: tokens the next try will cost.
- In the test, `rho` is pulled halfway (on a log scale) towards a baseline. The exact form is policy 2 in `sim.py`.

**What is real and what is simulated.** The tries, their token counts and their test results are real: Qwen2.5-Coder-0.5B-Instruct on the public MBPP jobs, 24 independent tries per job, temperature 0.8. The workplaces are simulated from those records: the share of hard jobs, the tokens needed to open a job (typically 50 to 6,000), and, in half of the workplaces, one change without warning. Each life lasts 200,000 tokens.

**Score.** Jobs solved, as a percentage of what a fixed patience tuned for that very workplace solves. Mean over 200 new workplaces.

**Rivals, all tuned on the same practice jobs and workplaces.** One fixed patience for all workplaces; a fixed number of tries; stop when a job costs more than a multiple of the recent price per solved job; spend tokens on tries in proportion to the opening cost of this job; the same with the average opening cost; a bandit that learns the number of tries; and the signal's own patience levels taken from another workplace (wrong moments).

**Pass marks.** Intervals are 99%, from 400 redraws of jobs and workplaces.
1. **S1, does self-set patience pay?** Signal minus the best fixed patience: at least +2 points, interval above 0.
2. **S2, does the timing matter?** Signal minus the same patience levels at the wrong moments: interval above 0.
3. **S3, does it beat every simple rule?** Signal minus each simple rule: interval above 0 for all of them.
4. **Second candidate, "foresight"** (policy 7: `rho` from separate averages of successes, opening costs and try costs): the same three marks, reported separately.

**Forecast.** S1 and S2 pass. S3 fails: in practice the average opening rule ties with the signal (97.7 against 97.2).

**Fresh data.** Scored run: the first 350 jobs of the MBPP test split (ids 11 to 360). The model had not attempted them when these rules were published. If a candidate passes S1, one confirmation follows on the other 150 jobs (ids 361 to 510) with a larger model, Qwen2.5-Coder-1.5B-Instruct, and no retuning. Each is run once and published either way.

**Disclosed.** Practice changed the question. Inside one workplace, a well-tuned fixed patience left almost nothing to win: a sudden shift was worth at most about 4%. The test therefore asks about many workplaces that nobody tuned for. Practice took four rounds and four versions of the signal; none of that counts as evidence. Practice used 96 jobs; more were planned, and the run was cut short to save time. Whether an MBPP job was in the model's training data is unknown.

**Earlier work.** The learning rule for `rho` and the leaving rule come from foraging research (Charnov 1976; Constantino and Daw 2015, PMC4624618). Serotonin neurons raise active persistence in mice (Lottem et al. 2018, PMC5843608). Splitting token budgets across jobs is an active field (arXiv 2611.06372, 2612.10099, 2606.03092, 2605.01214). We claim no new algorithm.

**Files.** `gen.py` (tries), `judge.py` (unit tests in a locked-down process), `sim.py` (policies), `places.py` (workplaces and settings tried), `tune.py`, `frozen.json` (chosen settings), `score.py` (the scored run), `data/` (practice records).
