# GlassFold model card

**Task:** choose a historical glass type from refractive index and eight oxide measurements. The model uses standardized Euclidean distance and inverse-distance weighted nearest neighbors. The full export stores 149 learned, standardized reference vectors and scale parameters; none of the official specimen IDs are used as features. Classes 1, 2, 3, 5, 6 and 7 correspond to the six observed UCI labels. No label 4 specimens are present. Scores are relative model votes, not calibrated probabilities. The separate harness uses score rank on calibration examples to build a prediction set.

| Frozen result | Count or value |
|---|---:|
| Selected 7-neighbor top label | 23/32 |
| Scaled one centroid per class | 13/32 |
| Training majority | 12/32 |
| Requested marginal set coverage | 90% |
| Correct label in held-out set | 30/32 |
| Mean number of labels | 1.75 |
| Sets with 1, 2, or 3 labels | 14, 12, 6 |

Exact duplicate measurement vectors are represented once; groups with conflicting labels are excluded before partitioning. The 214 original rows become 213 eligible unique observations. Deterministic domain-separated SHA-256 key order yields disjoint fit 117, development 32, calibration 32 and test 32. Choose k on development only; refit with fit and development rows, then freeze the calibration rank for scored test evaluation. Both known baselines use the same holdout and only fit-plus-development data. The true specimen source lots and acquisition context are unavailable: the design controls exact duplicate overlap, not unseen lab or production batches. Split conformal coverage concerns exchangeable examples and is marginal, not a guarantee for each class, group, or deployment. The test has one class-5 row and two class-3 rows, so its subgroup counts are descriptive.

[Weights](../../releases/glassfold/v0.1.0/verified-run/weights.json) · [Measurements and licensing](../../releases/glassfold/v0.1.0/PROVENANCE.md) · [Exact scores and splits](../../releases/glassfold/v0.1.0/verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Code MIT; derived measurement vectors and real example retain CC BY 4.0.
