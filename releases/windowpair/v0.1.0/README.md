# WindowPair v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Select two batch windows and route workloads to minimize worst excess padding.

Supply at least two rows [window size, padding tokens on workload one, ...] with distinct positive integer windows and aligned nonnegative integer counts. Output is [selected pair, worst excess tokens above each workload's best available value, assigned window per workload]. Routes use the cheaper member of the pair. Equal scores choose the lexicographically smallest pair and smaller route. This enumerates every pair and assumes no switching overhead. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[[1, 0, 8, 5], [2, 3, 3, 3], [3, 9, 0, 5]]`

Expected JSON output is `[[1, 3], 2, [1, 3, 1]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
