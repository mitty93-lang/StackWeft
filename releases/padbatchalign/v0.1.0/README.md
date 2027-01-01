# PadBatchAlign v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Plan token batches with aligned tensor widths and count equally efficient sorted partitions.

Use lengths for at most 10000 positive integer sequence lengths, limit for the maximum batch size (1 through 512), budget for the maximum padded token count per batch (1 through 10^12) and align for the width multiple (1 through budget). Each sequence must fit alone after rounding up. Reorder only compatible independent requests. Batches contain zero-based indices. First minimize batch count, then total padded tokens. The padding field counts added tokens. sorted_ways counts optimal cuts of the stable length ordering, excluding permutations. The reported solution prefers the earliest final cut recursively. Sorting any feasible grouping by maximum and filling its original sizes in ascending order cannot increase any maximum, so an optimum exists in contiguous sorted batches. Each final cut has a unique preceding prefix. Add its optimal count on ties. No measured runtime or billing benefit is implied.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"lengths": [5, 1, 6], "limit": 2, "budget": 16, "align": 4}
```

Expected output

```json
{"batches": [[1], [0, 2]], "padding": 8, "sorted_ways": 1}
```
