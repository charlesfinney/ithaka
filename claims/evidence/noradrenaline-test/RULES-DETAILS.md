# Details to RULES.md, written 28 December 2026, before the scored run

These notes change no rule. They state what the frozen code does where RULES.md leaves room for a guess.

1. **The 37 fixed temperatures:** 0.01; 0.1 to 3.0 in steps of 0.1; 3.5; 4; 5; 6; 8; 12.
2. **"Turns out best on that measure":** best mean over the 3,000 streams.
3. **99% interval:** mean paired difference, plus and minus 2.576 x standard deviation / square root of 3,000. The standard deviation divides by n. No bootstrap.
4. **Wilcoxon signed-rank:** two-sided. Zero differences are dropped, ties share the average rank, normal approximation without continuity correction (SciPy defaults for this size). The direction comes from the median and the interval.
5. **Calls to recover:** the first call with the new good tool is call 1. Both successes must fall after the break. The value is the number of the second success, at most 25. A break counts if break + 25 <= 240, with calls numbered from 0. The start of a stream is not a break.
6. **"Better median":** strictly better. Equal medians are a fail.
