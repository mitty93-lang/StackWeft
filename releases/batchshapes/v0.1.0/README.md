# BatchShapes v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Choose ordered inference batches from an explicit menu of compiled sequence widths.

Supply [maximum items, padded token limit, per-batch overhead, supported widths, sequence lengths]. Use positive integers except overhead can be zero. Widths must be nonempty. Each batch uses the smallest supported width fitting its longest input. Return [minimum cost, list of [exclusive end, width]] or [] if impossible. Cost is unused padded slots plus batch overhead. Prefer fewer batches then earlier final cuts recursively. Enumerating feasible last batches with optimal prefixes is exact since width and count never decrease as the batch extends. Arbitrary width menus handle irregular accelerator profiles. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[3, 20, 2, [3, 10], [2, 3, 9]]`

Expected JSON output is `[6, [[2, 3], [3, 10]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
