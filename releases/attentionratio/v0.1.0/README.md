# AttentionRatio v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Minimize worst proportional slowdown in a dense attention cost model with uncertain batch overhead.

Use up to 256 reorderable lengths of 1 to 1000000 tokens, limit 1 to 256 rows, alignment align 1 to 1000000 and peak 1 to 10^18 cells per head. A batch consumes its size times its squared longest length rounded up to alignment before squaring. Low and high (lowercase keys) bound overhead per batch in cell equivalents, integers from zero to 10^18. The ratio compares a fixed plan to the cheapest plan at the realized overhead. Return the minimum worst ratio as an exact fraction and every attaining nondominated [batch count, total cells] pair. With zero work use ratio one. Null indicates infeasibility. Each pairwise cost ratio is monotone or constant because its derivative has constant sign with positive denominator. The largest ratio over all competitors therefore peaks at an endpoint. Sorting by batch maximum and refilling in sorted order cannot increase any maximum. Dynamic programming tests each possible final batch. This model does not measure device latency.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"lengths": [1, 4, 4], "limit": 3, "align": 1, "peak": 48, "low": 0, "high": 30}
```

Expected output

```json
{"ratio": "31/26", "plans": [[2, 33]]}
```
