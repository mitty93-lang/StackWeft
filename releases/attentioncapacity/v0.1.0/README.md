# AttentionCapacity v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Find the smallest peak attention allocation that meets a total work budget including per-batch overhead.

Use up to 256 independent reorderable lengths of 1 to 1000000 tokens. Set limit to 1–256 rows, align to 1–1000000 tokens and launch and budget to integers from 0 to 10^18. A batch uses its row count times the squared maximum length rounded up to alignment before squaring. Total work sums these cells plus launch for each batch. Launch is excluded from peak allocation. Return minimum peak and least work at that peak, both null if infeasible. Refilling batches with sorted rows in order of increasing maximum preserves sizes without increasing maxima. For each peak a prefix recurrence checks every legal final batch. Binary search finds the first feasible peak because raising the cap never removes an option. No wall time or actual device memory is predicted.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"lengths": [1, 4, 4], "limit": 3, "align": 1, "launch": 20, "budget": 75}
```

Expected output

```json
{"peak": 32, "work": 73}
```
