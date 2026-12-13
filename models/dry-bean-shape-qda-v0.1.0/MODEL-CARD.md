# Dry Bean Shape Classifier v0.1.0

**Seven varieties · 16 measured features · CPU inference**

Project attribution: **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

| Split / method | Records | Correct | Macro-F1 |
|---|---:|---:|---:|
| Train / compact QDA | 8,102 | 7,474 | 0.9352 |
| Validation / compact QDA | 2,738 | 2,523 | 0.9327 |
| Held out / compact QDA | 2,703 | 2,489 | 0.9333 |
| Held out / prototype comparator | 2,703 | 2,406 | 0.9063 |

The benchmark model uses class-specific regularized covariance with shrinkage 0.01, chosen on validation. Binary32 coefficient values preserve 2,738/2,738 validation decisions while using 4,284 rather than 8,568 raw coefficient bytes. This raw comparison excludes normalization and JSON. Complete weights contain feature order, normalization and every class coefficient.

[Dry Bean, Murat Koklu and Ilker Ali Ozkan](https://doi.org/10.24432/C50S4B) · CC BY 4.0. MIT code and coefficients. The supplied dataset has no lot IDs and the release does not claim independent site or sensor validation. It accepts existing feature vectors, not images. [Data notice](https://github.com/mitty93-lang/StackWeft/blob/58080e19be8c812e892a4a02c844995cf349b57e/releases/dry-bean-shape-qda/v0.1.0/DATA-NOTICE.md) · [Evaluation and split fingerprints](https://github.com/mitty93-lang/StackWeft/blob/58080e19be8c812e892a4a02c844995cf349b57e/releases/dry-bean-shape-qda/v0.1.0/verified-run/evaluation.json).

Inference: `python inference.py verified-run/weights.json verified-run/example.json`. Recorded training: CPython 3.12.16, NumPy 2.3.5, one BLAS thread, Linux x86-64.

[Source](https://github.com/mitty93-lang/StackWeft/tree/58080e19be8c812e892a4a02c844995cf349b57e/releases/dry-bean-shape-qda/v0.1.0) · [Complete weights](https://github.com/mitty93-lang/StackWeft/blob/58080e19be8c812e892a4a02c844995cf349b57e/releases/dry-bean-shape-qda/v0.1.0/verified-run/weights.json) · [ZIP](https://github.com/mitty93-lang/StackWeft/blob/58080e19be8c812e892a4a02c844995cf349b57e/releases/dry-bean-shape-qda/StackWeft-dry-bean-shape-qda-v0.1.0.zip)

Weights SHA-256: `1f28c606f539f50835ae5ebe90fdb9714b213083bb4e882651b635ce667c9384`  
ZIP SHA-256: `bb901c0efe04c19e88f8e9e4d54fda1765687978171a29a3dfc30c06d97bdae9` 
