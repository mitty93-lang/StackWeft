# WindowRegret v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Choose a batching window that minimizes worst excess padding across measured workloads.

Supply a nonempty array of rows [window size, padding for workload one, padding for workload two, ...]. Use distinct positive integer windows and nonnegative token counts, with the same workloads in every row. Subtract each workload's best padding from its observed values. Minimize the largest difference, breaking ties by smaller window. Output is [window, worst excess tokens]. This compares supplied measurements only. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[[1, 0, 9], [2, 4, 4], [3, 9, 0]]`

Expected JSON output is `[2, 4]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
