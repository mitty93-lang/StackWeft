# WindowSwitch v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Minimize total padding plus switching cost across an ordered sequence of AI batching workloads.

Supply [switch penalty, rows]. Each row contains a distinct positive window size followed by one nonnegative integer padding count per workload in execution order. Use a common nonnegative integer penalty in token equivalents. Return [minimum cost, window sequence]. The first choice is free of switching charges. Equal costs favor the lexicographically smallest sequence. Dynamic programming retains the cheapest route ending in each window. Costs are supplied estimates. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[2, [[1, 0, 8, 0], [2, 5, 0, 5]]]`

Expected JSON output is `[4, [1, 2, 1]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
