# AttentionPeak v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Find the minimum peak dense attention allocation that fits an inference pass limit.

Use lengths for up to 10000 positive token lengths up to 10^6, limit for maximum rows per batch (1 to 512), passes for maximum batches (1 to 10000) and align for an integer width multiple (1 to 10^6). Only reorder independent compatible requests. A batch needs row count times the square of its aligned maximum width in cells per head. Zero-based indices identify a feasible layout. A null peak indicates row limits alone prevent a layout. Sort lengths in ascending order. Refilling groups in ascending order of their original maxima cannot increase any maximum. At a proposed peak the largest remaining request can share a batch with as many of its largest neighbors as fit. Removing that suffix from any feasible sorted partition consumes at least its last group. Greedy therefore minimizes batch count for a fixed peak. Binary search finds the first feasible peak. No other storage or runtime is modeled.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"lengths": [5, 1, 6], "limit": 2, "passes": 2, "align": 4}
```

Expected output

```json
{"batches": [[1], [0, 2]], "peak": 128}
```
