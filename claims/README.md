# The claims

`claims.json` is the ledger. The page [What we know, what broke](https://charlesfinney.github.io/ithaka/claims/) is built from it.

| Status | Meaning | What the gate demands |
|---|---|---|
| `held` | It passed its test | Every main result is a win |
| `beaten` | It works, but a simpler rule does better | A main win and a main loss |
| `no-gain` | Tested, no benefit measured | No main win and no main loss |
| `broke` | It failed its test | A main loss and no main win |
| `open` | Not tested in full | Nothing, but every number still needs data |

"Win" and "loss" mean that the confidence interval excludes zero. The gate works that out from the raw data; nobody types it in.

Some pass marks demand a win against several rivals. If one of them holds out, the claim failed: that comparison is a main result, and the text reports the wins beside it.

A claim may carry `rules`: the files that fixed its test before it ran. The gate refuses any later change to them.

The language model tests keep their raw answers as `.npz`, which plain Python can't read. `evidence/language-model/make.py` turns them into `cases.jsonl.gz`, one line per case, and the gate recalculates from that. Run the script again to check the step in between.

Large raw files may be compressed (`.jsonl.gz`). The hash then covers the compressed file.

A result counts as repeated only when someone outside the project gets it: not Charles Finney, not Nathanael J. Bocker, not Claude. Their file goes into `evidence/` and their name into `repeated_by`.

## Change a claim

1. Add new raw data to `evidence/`. Never edit or delete an old file.
2. Edit `claims.json`. Leave `sha256` empty for a new file.
3. Run `python claims/build.py --edition "what changed"`. This freezes the next edition and rebuilds the page.
4. Run `python claims/gate.py` and open a pull request. The gate runs there again, and a person decides.

`python claims/test_gate.py` tries to sneak bad entries past the gate.

## What the gate cannot do

It checks that a claim matches its data. It cannot tell whether the test was fair, whether the words oversell the numbers or whether a loss was never recorded. A reader has to do that.

The white paper is a separate document. When a claim changes, the paper changes by hand.
