# How to help

We are building a machine that wants to know: dopamine to learn, an alarm to try something new, serotonin for patience, stress to know when to stop. It's math, not biology, and much of it is still unproven. That is where you come in. You don't need to join anything. Pick one job, or tell us why a job is wrong.

## Three small jobs

### 1. Find a home for our failures

Our failed experiments sit in a table in the [first design](first-design/README.md#what-we-already-know-one-small-maze-run-twice). They deserve better. We want each one to live in the repo, with its claim, its result and the argument about it, so they travel with every clone.

**Do this:** take one row marked "Falsified as built" and show us how you would store it. Plain files, git notes, and a forge that keeps discussions in the repo, such as [Haxy](https://github.com/xit-vcs/haxy), are all fair game.

**Done when:** a stranger can clone the repo offline and read what failed, and why.

### 2. Beat us fairly

In Act 2 of the [demo](dopamine-hacking/code), the rules change and three copies of the AI forget in different ways. Our favorite wins, 40 wrong answers against 300. But the other two can't notice a changed rule, by design. A copy that simply rechecks every tool on a schedule might do as well.

**Do this:** add that copy to [`river.py`](dopamine-hacking/code/river.py) and run the free rehearsal.

**Done when:** we have its number next to ours. If it wins, we publish that.

### 3. Free the tests from Windows

Model-written code runs in a locked box, and [`jail.py`](dopamine-hacking/code/jail.py) starts that box through `wsl.exe`. So the tests fail on a plain Linux machine.

**Do this:** make `jail.py` run directly on Linux, with every protection still in place.

**Done when:** `test_demo.py`, `test_river.py` and `probe_jail.py` run on Linux, and every line of the probe says "blocked".

## How to send it

Open an [issue](https://github.com/charlesfinney/ithaka/issues) or a pull request. A question or a half-finished idea is fine. "This can't work, because..." is welcome too.

- We publish what we find, failures included.
- Say so if an AI helped you. Claude wrote much of our code, and we say that too.
- Your contribution goes out under the same [MIT license](LICENSE), and you keep the credit for it.
