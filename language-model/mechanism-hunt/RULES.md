# Mechanism hunt: screening and confirmation rules (fixed 2026-12-28 before any screen ran)

Exploratory. Nine mechanisms from Luo, Principles of Neurobiology, each reduced to ONE change to the plastic layer of the dopamine thread's bench
(frozen Qwen2.5-1.5B-Instruct = cortex; one learned row per answer; learns only from right or wrong). Code: mech.py.

Mechanisms tried (9) x tasks (2: DDXPlus patients, BANKING77 bank messages) = 18 screens. Every screen counts, failures included.

## Screen (practice files only)
- Each mechanism and each rival gets 60 random settings, each scored on practice orders 100-103 (share right after case 100).
- The best setting is then scored once on 8 fresh orders of the practice file (seeds 200-207). That number is the screen result.
- Rivals: the plain dopamine learner (the simple rule) and LinUCB (the strong engineering rival).
- A mechanism PASSES the screen if, on fresh orders, it beats the plain dopamine learner by at least 1.5 points on one task and loses no more than 1 point on the other.

## Confirmation (test files, untouched until the screen is done)
- Only screen passers go on, with settings frozen from the screen. 40 orders (seeds 9000-9039), share right after case 100.
- Interval: 95% paired bootstrap over cases (2,000 draws) of the per-case mean across orders.
- CONFIRMED if the gain over the plain dopamine learner is at least +1 point with the interval above 0, on the task where it passed the screen.
- Also reported, no verdict: gain over LinUCB.
- Every scored test run is counted in the README.
