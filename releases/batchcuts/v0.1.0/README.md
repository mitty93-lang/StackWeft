# BatchCuts v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Partition ordered model inputs into contiguous batches under item and padded-token limits.

Supply [max items, padded token limit, overhead per batch, lengths]. Limits and sequence lengths are positive integers. Overhead is a nonnegative integer in token equivalents. Each batch uses count times longest length. Return [padding plus overhead, exclusive end offsets], or [] if any sequence cannot fit. Preserve input order. Minimize cost, then batch count, then prefer earlier last cuts recursively. Each candidate last batch extends an optimal prefix. Scanning backwards stops as soon as padded size exceeds the limit, since appending an item cannot reduce it. Runtime is O(number of inputs times max items), storage linear. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[3, 24, 2, [2, 2, 8, 8]]`

Expected JSON output is `[4, [2, 4]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
