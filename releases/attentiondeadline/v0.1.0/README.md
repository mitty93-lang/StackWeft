# AttentionDeadline v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Find the largest per-batch overhead that still fits a fixed dense attention work budget.

Use up to 256 reorderable lengths of 1 to 1000000 tokens, limit 1 to 256 rows, alignment align 1 to 1000000 and peak 1 to 10^18 cells per head. A batch consumes its size times its squared longest length rounded up to alignment before squaring. Set budget to an integer from zero to 10^18 cell equivalents. Each nondominated [batch count k, total padded cells c] permits overhead up to (budget minus c) divided by k. Return the largest nonnegative bound as an exact fraction with all attaining nondominated plans. Return null if impossible or unbounded for empty input. Sorting batches by maximum and refilling in sorted order cannot increase any maximum. A prefix dynamic program tests each last batch. The budget models work, not wall time.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"lengths": [1, 4, 4], "limit": 3, "align": 1, "peak": 48, "budget": 63}
```

Expected output

```json
{"overhead": "15", "plans": [[1, 48], [2, 33]]}
```
