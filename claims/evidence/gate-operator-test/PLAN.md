# Maze test 2: rules written before the scored run (2026-12-27)

Not registered publicly. The order rests on the file times and the hashes in `HASHES.txt`.

## Frozen before the run
- Code as hashed. Settings were tuned only on practice seeds 0 to 59 (gate) and 0 to 23 (operators), with a similar number of settings tried for each rival.
- Gate: delta 0.02. Fuel light: 0.9 of the reserve cap. Certification share 0.3. Estimate window 10. Library size 1.5 times the certified count. Own-map threshold 0.85. Familiarity penalty 0.5.
- The harshness of the gate world was chosen from greedy and ungated Planetes only: greedy lives well before the shift, ungated straying goes broke.
- Fresh seeds: 3000 to 3199 (gate) and 4000 to 4199 (operators). One run. No early stop, no second try.
- Every pass needs a 99% interval of the same-seed difference that excludes zero.

## Pass rules
| Test | Passes only if |
|---|---|
| G1 The gate does something | Gated Planetes earns more reward AND collapses less often than ungated Planetes |
| G2 The gate earns its complexity | It earns more reward than the same agent with a plain fuel light |
| S1 Straying pays at all here | Gated Planetes earns more reward than the greedy agent that never strays |
| O1 The paper's own rule | At depth 6 to 8, certified operators beat all operators and the frequency library, and success decays more slowly with depth than for all operators |
| O2 Certification earns its cost | At depth 6 to 8, certified operators beat each of: plain success-rate estimates, one-step-at-a-time choice, own map plus search |
| C The familiarity penalty helps | With all colours equally likely, Planetes with the penalty beats plain Planetes AND a simple count bonus at depth 6 to 8 |

If G1 passes and G2 fails: keep a spending limit, drop the certified interval from the gate.
If O1 passes and O2 fails: trust matters, the certificate does not.

## What the practice seeds already showed
G1 and O1 looked likely to pass. G2, S1 and O2 looked likely to fail. C was open. The scored run can confirm or overturn this; it is not a blind prediction.

## Secondary, reported whatever they show
Gate worlds that are calm, mild and severe; the pilot's hand-built maze with a marsh; operator training budgets of half and double; width; per-operator error and recovery rates.
