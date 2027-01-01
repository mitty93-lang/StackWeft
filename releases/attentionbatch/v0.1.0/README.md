# AttentionBatch v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Minimize dense attention cells for aligned token batches under row and memory limits.

Input lengths are up to 10000 positive integer token counts for independent compatible requests. limit is the maximum rows per batch (1 to 512), align the positive integer width multiple, cells the maximum dense attention cells per batch (1 to 10^12). Each request must fit alone. A batch of m rows and aligned maximum width w requires m times w squared cells. Minimize batch count first and total cells second. indices start at zero. excess compares allocated cells to the sum of unpadded squared lengths. sorted_ways counts equally optimal cuts of the stable sorted order. Prefer the earliest last cut on ties. As in PadBatchAlign, sorting groups by maximum and refilling the same group sizes from ascending lengths cannot increase any maximum. A prefix recurrence therefore suffices. This model excludes other memory, sparse attention and measured performance.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"lengths": [5, 1, 6], "limit": 2, "cells": 128, "align": 4}
```

Expected output

```json
{"batches": [[1], [0, 2]], "excess": 82, "sorted_ways": 1}
```
