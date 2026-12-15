# WindowQuota v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Choose an ordered AI batching schedule with a hard limit on window changes.

Supply [maximum switches, rows]. Each row contains a unique positive integer window size followed by its nonnegative integer padding counts for successive workloads. All rows cover the same nonempty workload sequence. Return [total padding, switches used, route]. Minimize padding first, then switches, then route in lexicographic order. The first selection is free. Dynamic programming keeps the best prefix for each last window and switch count. This models a hard deployment constraint with supplied padding measurements. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, [[1, 0, 8, 0], [2, 5, 0, 5]]]`

Expected JSON output is `[5, 1, [1, 2, 2]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
