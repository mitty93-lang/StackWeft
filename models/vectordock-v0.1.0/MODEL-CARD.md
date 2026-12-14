# VectorDock archive retrieval model

The complete model stores training-derived normalization for 72 dimensions and 328 authentic normalized reference vectors. Earlier archive dates are sampled per year and label before reference construction; class is not a vector coordinate. Missing weather measures use the training median. By design many UCI values are from forecast-mode variables recorded in the original archive.

Fit: 1,804 days through 2002. Development: 364 in 2003. Holdout: 366 in 2004. Metric selection uses development alone, preferring true positives while penalizing each false positive at one-third weight, then accuracy as tie breaker. Refit excludes 2004.

| Frozen archive holdout | Correct | Source positives recovered | False positives |
|---|---:|---:|---:|
| Selected L2 three-neighbor vote | 308/366 | 6/11 | 53 |
| Cosine three-neighbor vote | 308/366 | 10/11 | 57 |
| Majority only | 355/366 | 0/11 | 0 |

The trained variant trades aggregate accuracy and added false positives for historic positive recovery. This is only retrospective retrieval assessment. No operational air-quality, hazard or health use. Exact vector queries are independent of the model.

[Provenance](../../releases/vectordock/v0.1.0/PROVENANCE.md) · [Weights](../../releases/vectordock/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/vectordock/v0.1.0/verified-run/evaluation.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
