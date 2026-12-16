# BatchBlocks v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Plan inference calls with profile-specific block padding, token limits and quadratic attention budgets.

Input [maximum calls, profiles, window, requests]. Each request is [positive length, arrival tick, nonblank group string, integer dispatch deadline at or after arrival]. Ticks are nondecreasing. The window, ticks and call limit are nonnegative integers. Supply at least one profile [maximum rows, maximum length, maximum total tokens, maximum attention cells, block size, flat price] of positive integers. Each input length counts unpadded tokens. The maximum length applies before padding. Round the longest length up to a multiple of block size. Multiply this padded length by its row count and reject products above the total token limit. Also require row count times squared padded length to fit the attention cell limit. This models one dense attention matrix per row and does not predict memory consumption for a specific implementation. A call serves a contiguous block from one group whose last and first ticks differ by at most the window. Dispatch each call at the last arrival in that call. All included deadlines must hold. Calls have no duration in this model.

Output [calls, price, plan] at the first feasible call count and every subsequent price decrease. Each plan lists [profile index, request indices] with zero-based indices. An impossible queue gives []. For each call allowance and end position, try the earliest feasible start per profile after the last group change, expired tick or oversize request and within row and token capacity. Truncating any feasible prefix plan preserves feasibility and cannot increase cost, so later starts cannot improve price. Binary search finds the first arrival strictly after each deadline. At that index and later, exclude starts at or before that expired request. A decreasing deque of lengths tracks the maximum for each profile. Advance the start until both products fit. Extending a batch cannot reduce either product. Each index enters and leaves the deque at most once per profile and layer. Time O(requests log(requests+1) + calls × requests × profiles) plus output. Reference https://docs.ray.io/en/latest/serve/advanced-guides/dyn-req-batch.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[2, [[2, 3, 8, 31, 2, 7]], 3, [[1, 0, "a", 3], [3, 1, "a", 3]]]`

Expected JSON output is `[[2, 14, [[0, [0]], [0, [1]]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
