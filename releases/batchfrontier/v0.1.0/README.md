# BatchFrontier v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Return every nondominated call-count and price combination with an executable inference grouping.

Input [maximum calls, nonempty list of [row limit, width, price], sequence lengths]. Use positive integers except that maximum calls may be zero. Requests must be reorderable. Return rows [calls, total price, list of [profile index, original input indices]] in increasing calls and strictly decreasing cost. Indices start at zero. No feasible allocation returns []. Empty input returns [[0,0,[]]].

For any plan, sort rectangles by width descending. Exchanging inverted lengths preserves fit and cost. Thus contiguous groups in descending length order suffice. For a fixed last rectangle take its longest fitting suffix since removing items cannot raise the minimum prefix cost or required calls. Each layer optimizes every prefix under one extra call. A repeated layer is a fixed point. Record the first feasible solution and only strict price improvements, which must use all calls at that layer. Ties prefer fewer calls, earlier last cuts and lower profile indices. Runtime O((n+p) log(n+1) + n p min(n,limit)) for p profiles plus output. Prices are additive. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[2, [[2, 5, 9], [1, 5, 3]], [5, 4]]`

Expected JSON output is `[[1, 9, [[0, [0, 1]]]], [2, 6, [[1, [0]], [1, [1]]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
