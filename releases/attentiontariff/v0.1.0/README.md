# AttentionTariff v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Find the exact per-batch overhead intervals where each inference batch count minimizes total cost.

Supply up to 256 independent reorderable token lengths from 1 to 1000000, integer row limit from 1 to 256, alignment multiple align from 1 to 1000000 and peak cells per head from 1 to 10^18. Each batch consumes its size times the square of its maximum length rounded up to alignment. Each interval lists batch count, total cells, lower and upper inclusive overhead per batch in cell equivalents. Null means unbounded above. Ties include both endpoints. Empty intervals list means infeasible. Sorting batches by maximum and refilling the same sizes in sorted order cannot increase any maximum. Dynamic programming checks sorted final groups for each prefix and batch count. Intersecting all pairwise cost inequalities gives the nonnegative overhead interval for each nondominated option. No runtime prediction.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"lengths": [4, 1, 4], "limit": 3, "align": 1, "peak": 48}
```

Expected output

```json
{"intervals": [[1, 48, "15", null], [2, 33, "0", "15"]]}
```
