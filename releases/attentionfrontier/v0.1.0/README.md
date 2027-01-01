# AttentionFrontier v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Compute the exact tradeoff between inference batch count and total padded attention cells under a peak cap.

Supply up to 256 independent reorderable token lengths from 1 to 1000000, integer row limit from 1 to 256, alignment multiple align from 1 to 1000000 and peak cells per head from 1 to 10^18. Each batch consumes its size times the square of its maximum length rounded up to alignment. Frontier pairs are batch count and minimum total cells. Only strict improvements appear. An empty frontier means infeasible. Sorting batches by maximum and refilling the same group sizes with lengths in sorted order cannot increase any maximum. A dynamic program therefore checks feasible sorted final groups for each prefix and exact batch count. Individual aligned squares give a lower bound. Device latency and non-attention memory are outside this model.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"lengths": [4, 1, 4], "limit": 3, "align": 1, "peak": 48}
```

Expected output

```json
{"frontier": [[1, 48], [2, 33]]}
```
