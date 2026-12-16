# WindowTransit v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Optimize AI batch padding with directional transition costs and forbidden window changes.

Supply [rows, matrix]. Each row gives a unique positive integer window size and nonnegative integer padding counts for the same ordered workloads. Matrix entry i,j is the nonnegative integer cost of moving from row i to row j in padding-equivalent units, or null if prohibited. Require zero on the diagonal. The first choice is free. Return [total cost, route] with the lexicographically smallest window sequence on ties. Dynamic programming retains the cheapest prefix ending at each window since future costs depend only on the current choice. Intended for moderate sequences. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[[[1, 0, 8, 0], [2, 5, 0, 5]], [[0, 1], [2, 0]]]`

Expected JSON output is `[3, [1, 2, 1]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
