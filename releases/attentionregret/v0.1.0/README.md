# AttentionRegret v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Choose a fixed inference batch plan that minimizes worst-case excess attention cost over an uncertain launch overhead.

Use up to 256 reorderable lengths of 1 to 1000000 tokens, limit 1 to 256 rows, alignment align 1 to 1000000 and peak 1 to 10^18 cells per head. A batch consumes its size times its squared longest length rounded up to alignment before squaring. Low and high (lowercase keys) bound overhead per batch in cell equivalents, integers from zero to 10^18. For each nondominated [batch count, total cells] plan, regret is the largest excess cost over the cheapest plan for the realized overhead. The maximum of affine differences is convex so the two endpoints suffice. Refilling batches in increasing maximum order with sorted rows cannot increase any maximum. Prefix dynamic programming tests every possible last group. Return all minimizing nondominated plans or null regret for infeasibility. This is a cost model, not a latency benchmark.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"lengths": [1, 4, 4], "limit": 3, "align": 1, "peak": 48, "low": 0, "high": 30}
```

Expected output

```json
{"regret": 15, "plans": [[1, 48], [2, 33]]}
```
