# BatchSequence v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Find the price and call-count tradeoffs for inference requests that must stay in input order.

Input [maximum calls, nonempty list of [rows, width, price], request lengths]. Use positive integers except that maximum calls may be zero. Each invocation costs its listed price and must contain a contiguous group in the original order. Output rows [calls, total cost, list of [zero-based profile index, original indices]] for the first feasible plan and each strict price improvement. Impossible inputs give [] and an empty workload gives [[0,0,[]]].

For each profile track the boundary just after the most recent oversized request. The longest fitting suffix starts at the later of that boundary and end minus row capacity. Shortening the preceding prefix cannot increase optimal cost or required calls since trailing requests can be deleted without breaking order. Thus only this suffix is needed per profile. One dynamic programming layer per call limit considers all final profiles. Ties favor fewer calls, earlier last cuts and lower profile indices. A repeated layer is a fixed point. Runtime O(n p min(n,limit)) plus input and output, for p profiles. Reference https://huggingface.co/docs/transformers/pad_truncation

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[3, [[2, 5, 7], [1, 1, 1]], [5, 1, 5]]`

Expected JSON output is `[[2, 14, [[0, [0]], [0, [1, 2]]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
