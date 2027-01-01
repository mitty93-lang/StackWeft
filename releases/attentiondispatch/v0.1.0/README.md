# AttentionDispatch v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Minimize dense attention cells plus a fixed cost per inference batch under a peak cell cap.

Use lengths of 1 to 1000000 tokens for up to 10000 independent reorderable rows. Set limit to 1–256 rows, align to a multiple of 1–1000000 tokens, peak to 1–10^18 cells per head and launch to 0–10^18 cell equivalents per batch. Each batch uses its size times the square of its longest length rounded up to alignment. Sorting batches by maximum length and refilling them with sorted rows at the same sizes cannot increase any maximum. A prefix dynamic program therefore checks every feasible final sorted batch. Ties favor an earlier start. Output uses original zero-based row indices. Null means even a singleton cannot fit. This cost model omits other device storage and does not predict latency.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"lengths": [4, 1, 4], "limit": 3, "align": 1, "peak": 48, "launch": 5}
```

Expected output

```json
{"cost": 43, "batches": [[1], [0, 2]]}
```
