# BatchAlign v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Partition ordered model inputs with per-sequence alignment and a hard padded-token limit.

Supply [maximum items, token limit, overhead, alignment, lengths]. Limits, alignment and lengths are positive integers. Overhead is a nonnegative integer cost per batch. Each sequence in a batch receives the longest length rounded up to the alignment multiple. Return [padding plus overhead, exclusive batch ends], or [] when any input is infeasible. Minimize cost, then number of batches, then earlier final cuts recursively. Each last batch extends an optimal prefix. Extending backward cannot reduce padded size, so the first oversized candidate ends the search. Time is O(inputs times maximum items) with linear storage. Setting alignment to one recovers BatchCuts. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[4, 16, 2, 4, [3, 4, 5, 8]]`

Expected JSON output is `[8, [2, 4]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
