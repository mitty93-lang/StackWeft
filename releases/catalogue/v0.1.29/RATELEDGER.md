# RateLedger v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## About

RateLedger estimates charges and totals capacity consumed from a recorded usage export and a versioned rate table. Model operators and FinOps teams can compare experiments, check an internal budget, reconcile repeat events, and hand an auditor the exact input file hashes. It works without a cloud account or a billing connector. The original source is MIT, so teams can inspect how each recorded unit was counted and adapt the same checks.

## Quick start

Python 3.10+, standard library only. Run the complete measured example and a USD budget check:

```sh
python rateledger.py rates.json usage.json --budget warmed USD 0.0002208
python -m unittest discover -v
```

The example has six measured durations from the [public LocalEmber CPU benchmark](https://raw.githubusercontent.com/mitty93-lang/DeepThan0sSnap/08e58207ac7f35009a5e18581602d7c098bcad01/releases/localember/v0.1.0/benchmark-result.json). It compares charges *if* those durations were billed as requests with a two-vCPU allocation, using the [Cloud Run posted pricing](https://cloud.google.com/run/pricing) Iowa request-based active-CPU list-rate example. LocalEmber did not execute on Cloud Run. We multiply elapsed seconds by 2 allocated vCPUs for explicitly comparable capacity; the result is not measured physical core use. The fixture is derived from original published timings; no invented observations. No provider API is called.

The warmed group consumes 8.8892 allocated vCPU-seconds, rounds per event to 9.2, and has a modeled CPU charge of USD 0.0002208. The three cold-start observations total 12.7246 allocated vCPU-seconds, round to 13, and cost USD 0.000312 in this example. These are separate sample groups, not a total end-to-end server bill. Memory, requests, egress, credits, discounts and taxes are not included in this fixture.

## Reference

The rates object uses schema `stackweft.rates.v1` and a `rates` array. For each row, set `sku`, `unit`, `currency`, `unit_price`, `price_basis`, `increment` and `source`. Unit choices are `vcpu_second`, `gib_second`, `request`, `input_token` and `output_token`. The billing increment is in the named unit; for 100 ms at two allocated vCPUs, the increment is 0.2 vCPU-seconds. Set `price_basis` to 1 for per-unit or 1000000 for per-million pricing. Use exact, nonnegative decimal strings with at most 12 fractional places; currency is a three-letter uppercase code. The source is a descriptive HTTPS record, not a network call.

The usage object uses `stackweft.metered-usage.v1` and `events`. Every event supplies `event_id`, `group`, `sku`, `unit` and `quantity`. Choose a stable unique event ID for each provider meter. An exact replay counts once, and a conflicting replay rejects the input. The report preserves raw and rounded totals by workload and SKU, charges and budgets by workload/currency, and SHA-256 input hashes. Different currencies never net. Allocation totals report resource consumption, not peak concurrency, forecast demand or invoice authorization. For providers applying increments at an invoice or instance level, export events at that actual aggregation boundary.

CLI exit 0 means the supplied budgets pass; 2 means accounting succeeded but a budget was exceeded; 1 means input or configuration was rejected. Inputs are bounded to two 4-MiB JSON files, 2,000 rates, 25,000 events. Duplicate JSON keys, missing SKUs, mixed units and budgets for nonexistent group/currency values are rejected.
