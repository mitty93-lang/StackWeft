# BatchLocal v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft

Plan inference calls with bounded causal attention windows and prefix-aware block padding.

Input [maximum calls, profiles, window, requests]. Each request is [positive length, arrival tick, nonblank group string, integer dispatch deadline at or after arrival]. Ticks are nondecreasing. The window, ticks and call limit are nonnegative integers. Supply at least one profile [maximum rows, maximum length, maximum total tokens, maximum attention cells, block size, flat price, prefix length, attention span] with six positive integers, a nonnegative prefix length and a nonnegative integer span. Each input length counts unpadded tokens. The maximum length applies to the raw request. Add the profile prefix length to each request for resource accounting. Round the longest prefixed length up to a multiple of block size. Multiply this padded length by its row count and reject products above the total token limit. Also require row count times the pair count to fit the attention cell limit. For padded length L, count L squared pairs for span zero (full attention). For positive span S, each query sees at most S keys including itself. With V=min(S,L), summing min(i,S) for i from 1 through L gives V(2L−V+1)/2 pairs per padded row. This is monotone in L. A span at least L gives ordinary causal attention. This counts logical pairs including padded positions and does not predict memory consumption for a specific implementation. A call serves a contiguous block from one group whose last and first ticks differ by at most the window. Dispatch each call at the last arrival in that call. All included deadlines must hold. Calls have no duration in this model.

Output [calls, price, plan] at the first feasible call count and every subsequent price decrease. Each plan lists [profile index, request indices] with zero-based indices. An impossible queue gives []. For each call allowance and end position, try the earliest feasible start per profile after the last group change, expired tick or oversize request and within row and token capacity. Truncating any feasible prefix plan preserves feasibility and cannot increase cost, so later starts cannot improve price. Binary search finds the first arrival strictly after each deadline. At that index and later, exclude starts at or before that expired request. A decreasing deque of lengths tracks the maximum for each profile. Advance the start until both products fit. Extending a batch cannot reduce either product. Each index enters and leaves the deque at most once per profile and layer. Time O(requests log(requests+1) + calls × requests × profiles) plus output. Reference https://docs.ray.io/en/latest/serve/advanced-guides/dyn-req-batch.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[2, [[2, 3, 8, 14, 2, 7, 1, 2]], 3, [[1, 0, "a", 3], [2, 1, "a", 3]]]`

Expected JSON output is `[[1, 7, [[0, [0, 1]]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
