# BatchRates v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Select a minimum-cost inference plan using measured or quoted costs for each batch shape.

Input [nonempty list of [row limit, width limit, price], sequence lengths]. Use positive integers. Each invocation costs its listed price even if partly filled. Prices may be nonmonotonic and use any single consistent unit. Requests must be reorderable. Output [minimum total price, batches] with each batch [zero-based profile index, original request indices]. An impossible request returns []. Ties favor fewer invocations, earlier last cuts, then lower profile indices.

Sort chosen profiles by decreasing width. Exchanging inverted request lengths preserves fit and price. Thus optimal assignments exist with contiguous groups in descending length order. For each final profile use the longest fitting suffix because deleting requests cannot increase the best prefix price or invocation count at equal price. Binary search finds the suffix. Time O(n p log(n+1)) for p profiles. The model assumes additive costs without concurrency. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[[[2, 5, 9], [1, 5, 3], [2, 2, 4]], [5, 1, 2]]`

Expected JSON output is `[7, [[1, [0]], [2, [2, 1]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
