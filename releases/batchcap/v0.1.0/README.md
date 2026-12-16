# BatchCap v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Find the lowest priced allocation of reorderable inference requests under a hard dispatch limit.

Input [maximum calls, nonempty list of [rows, width, price], sequence lengths]. The limit is a nonnegative integer. Other values are positive integers. Each invocation costs its full listed price. Return [total price, list of [profile index, original input indices]] with zero-based indices. Return [] when impossible. Ties prefer fewer calls, then earlier last cuts, then lower profile indices. Model assumptions are additive cost and independent requests.

Sort profiles in any feasible plan by descending width. Exchanging inverted assignments preserves fit and price, so descending lengths suffice. For each last profile take the longest fitting suffix because removing requests from the prefix cannot increase its best cost or call count at equal cost. A layer stores the best prefix results under one more call. A repeated layer is a fixed point. Time O((n+p) log(n+1) + n p min(limit,n)) for p profiles. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, [[2, 5, 9], [1, 5, 3]], [5, 4]]`

Expected JSON output is `[9, [[0, [0, 1]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
