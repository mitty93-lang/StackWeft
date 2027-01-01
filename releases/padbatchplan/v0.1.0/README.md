# PadBatchPlan v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Minimize inference batch count and then padding under a per-batch token budget.

Input lengths contains at most 10000 positive integer token counts. Limit each batch to limit rows (1 to 512) and budget padded tokens (1 to 10^12). Every length must fit alone. Each row pads to its batch maximum. Use independent requests from a single compatible model. Output batches use zero-based input indices. Sort any feasible grouping by increasing batch maximum. Refilling those group sizes from sorted lengths cannot increase any maximum because the first groups already contained that many rows under their last maximum. It suffices to consider contiguous sorted batches. Dynamic programming compares every feasible final batch per prefix, preferring the earliest last cut on ties. No throughput or price is inferred.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"lengths": [9, 1, 8], "limit": 2, "budget": 18}
```

Expected output

```json
{"batches": [[1], [2, 0]], "padding": 1}
```
