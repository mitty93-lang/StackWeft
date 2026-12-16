# BatchVolume v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Plan ordered inference calls under joint token, row, group and deadline constraints.

Input [maximum calls, profiles, window, requests]. Each request is [positive length, arrival tick, nonblank group string, integer dispatch deadline at or after arrival]. Ticks are nondecreasing. The window, ticks and call limit are nonnegative integers. Supply at least one profile [maximum rows, maximum length, maximum total tokens, flat price] of positive integers. Each length counts actual tokens without padding. Sum lengths within a call and reject sums above that profile’s total token limit. A call serves a contiguous block from one group whose last and first ticks differ by at most the window. Dispatch each call at the last arrival in that call. All included deadlines must hold. Calls have no duration in this model.

Output [calls, price, plan] at the first feasible call count and every subsequent price decrease. Each plan lists [profile index, request indices] with zero-based indices. An impossible queue gives []. For each call allowance and end position, try the earliest feasible start per profile after the last group change, expired tick or oversize request and within row and token capacity. Truncating any feasible prefix plan preserves feasibility and cannot increase cost, so later starts cannot improve price. Binary search finds the first arrival strictly after each deadline. At that index and later, exclude starts at or before that expired request. Prefix sums measure volume in constant time. Each profile advances its start until the sum fits. Positive lengths ensure these starts never retreat. Time O(requests log(requests+1) + calls × requests × profiles) plus output. Reference https://docs.ray.io/en/latest/serve/advanced-guides/dyn-req-batch.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[2, [[3, 5, 4, 6]], 4, [[3, 0, "a", 4], [2, 1, "a", 4], [2, 2, "a", 4]]]`

Expected JSON output is `[[2, 12, [[0, [0]], [0, [1, 2]]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
