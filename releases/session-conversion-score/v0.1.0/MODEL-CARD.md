# WeftCart Session Score · v0.1.0

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

## About

WeftCart estimates a shopping-session conversion score from six completed-session counts and durations. Its fixed table of feature bins is inspectable and reproduces on CPUs without a model server. Use the release to compare models retrospectively and to audit how seasonality affects the benchmark.

## Quick start

```sh
python inference.py verified-run/weights.json verified-run/example.json
```

The command returns the `conversion_score` for a real UCI example using the full published weights.

## Verified results

| Method | Average precision | ROC AUC | Brier score ↓ |
|---|---:|---:|---:|
| Released binned model | 0.2929 | 0.6714 | 0.1627 |
| Log-linear baseline | 0.3330 | 0.6900 | 0.1599 |
| Constant training prevalence | 0.2066 | 0.5000 | 0.1711 |

The November–December holdout contains 4,725 sessions and 976 purchases. The released model improved on a constant baseline on this holdout; the log-linear baseline performed better. The constant baseline had the best September–October validation Brier score (0.1688). This is a retrospective benchmark on completed sessions. The compact integer representation shifted test scores by at most 0.00000213 compared with the unrounded model.

Data: [UCI Online Shoppers Purchasing Intention](https://doi.org/10.24432/C5F88Q), CC BY 4.0. Original source and complete weights: MIT.
