# MeterBend model card

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Scope

MeterBend turns archived CPU utilization into a prioritized human-review list. This is a narrow local instance of [time-series anomaly detection documented in BigQuery](https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/bigqueryml-syntax-ai-detect-anomalies). MeterBend does not implement TimesFM or claim equivalent performance.

The export workflow maps to SW-12-01 Model observability as a narrow compute-utilization review step; it does not monitor models or infrastructure live. The anomaly-scoring model maps to SW-08-03 Anomaly detection.

## Results

Eight real CPU traces from Numenta NAB were divided by entire trace: four for fitting, two for selecting settings, two reserved from fitting and numerical selection. Moving from a global cutoff to causal score ranking and alert spacing corrected an initial run that flagged every row. That initial failure was observed on the test traces; the revised result is retrospective, not a pristine first-use test.

| Test on 7,992 usable readings | Label windows hit | Flagged rows | Point-level F1 |
| --- | ---: | ---: | ---: |
| Learned model | 3/3 | 580 | 0.06294 |
| Simple deviation baseline | 3/3 | 611 | 0.06693 |

The learned model flags fewer points but trails the baseline on point F1. It is experimental. The baseline is included and selectable. Both methods flag normal points and can miss sustained anomalies. One trace had no labelled windows. These are review aids, not measurements of general alerting performance.

## Weights and reproduction

[Complete weights](../../releases/meterbend/v0.1.0/verified-run/weights.json) include seven coefficients, scaling, intercept and selected threshold. [Evaluation](../../releases/meterbend/v0.1.0/verified-run/evaluation.json) contains all file hashes, splits and counts. The original regression code applies only past values, ranks a score against trailing observations, and spaces review flags. The inference tool uses Python’s standard library. Exact training replay requires [requirements-training.txt](../../releases/meterbend/v0.1.0/requirements-training.txt), the file inventory in the evaluation receipt, and the matching upstream paths from the [pinned NAB revision](https://github.com/numenta/NAB/tree/ea702d75cc2258d9d7dd35ca8e5e2539d71f3140). Run `python train.py nab_data replay`, with NumPy 2.3.5 and scikit-learn 1.8.0 and one BLAS thread for exact byte comparison.

[Immutable weights](https://github.com/mitty93-lang/StackWeft/blob/da98f8cfecc906c2032e2588766e009fd46bf6f9/releases/meterbend/v0.1.0/verified-run/weights.json) · [Download ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/da98f8cfecc906c2032e2588766e009fd46bf6f9/releases/meterbend/StackWeft-meterbend-v0.1.0.zip)
