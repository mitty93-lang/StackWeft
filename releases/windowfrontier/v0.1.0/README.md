# WindowFrontier v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Enumerate the trade-off between total batch padding and window changes for ordered AI workloads.

Supply rows of [window size, padding for workload one, ...]. Require distinct positive integer sizes and aligned nonnegative integer padding counts. Output lists [changes, padding, route] in increasing order of changes. Every listed route strictly improves padding over all routes with fewer changes. Ties use the lexicographically smallest route. For each ending window and change count the algorithm retains the minimum-cost prefix, because every continuation adds the same costs to equivalent states. Intended for moderate workload sequences. Input costs exclude switching overhead. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[[1, 0, 5, 0], [2, 3, 0, 3]]`

Expected JSON output is `[[0, 5, [1, 1, 1]], [1, 3, [1, 2, 2]], [2, 0, [1, 2, 1]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
