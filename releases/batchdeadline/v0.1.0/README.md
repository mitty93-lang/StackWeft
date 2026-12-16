# BatchDeadline v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Minimize ordered inference batch costs with individual inclusive dispatch deadlines.

Input [maximum calls, profiles, window, requests]. Each request is [positive length, arrival tick, nonblank group string, integer dispatch deadline at or after arrival]. Ticks are nondecreasing. The window, ticks and call limit are nonnegative integers. Supply at least one profile [maximum rows, maximum length, flat price] of positive integers. A call serves a contiguous block from one group whose last and first ticks differ by at most the window. Dispatch each call at the last arrival in that call. All included deadlines must hold. Calls have no duration in this model.

Output [calls, price, plan] at the first feasible call count and every subsequent price decrease. Each plan lists [profile index, request indices] with zero-based indices. An impossible queue gives []. For each call allowance and end position, try the earliest feasible start per profile after the last group change, expired tick or oversize request and within row capacity. Truncating any feasible prefix plan preserves feasibility and cannot increase cost, so later starts cannot improve price. Binary search finds the first arrival strictly after each deadline. At that index and later, exclude starts at or before that expired request. This boundary advances monotonically. Time O(requests log(requests+1) + calls × requests × profiles) plus output. Reference https://docs.ray.io/en/latest/serve/advanced-guides/dyn-req-batch.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[3, [[3, 5, 4]], 5, [[1, 0, "a", 4], [2, 1, "a", 1], [3, 2, "a", 3]]]`

Expected JSON output is `[[2, 8, [[0, [0, 1]], [0, [2]]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
