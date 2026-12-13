# RaisinMorph v0.1.0

## About

A portable CPU model that classifies an already measured raisin as Kecimen or Besni from seven optical morphology measurements. It gives food-grading researchers and classrooms an inspectable baseline for comparing hand-measured or extracted image features. It does not process raw pictures or certify a variety in a commercial grading process.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

From the extracted package with Python 3.11+:

```sh
python inference.py verified-run/example.json
python -m unittest -v
```

The example is an actual held-out vector. Provide exactly the seven field names shown; area and convex area are image pixel areas, axis lengths and perimeter are in image pixels, and eccentricity and extent are dimensionless. The CLI accepts one JSON record or up to 10,000 records. It outputs the predicted variety and a model score for Besni; the score is not calibrated as a probability on a new imaging system.

## Data and measured results

[UCI Raisin](https://doi.org/10.24432/C5660T) contains 900 measured points from a published two-variety imaging study. See [DATA-NOTICE.md](../../releases/raisin-morph/v0.1.0/DATA-NOTICE.md) for attribution, CC BY 4.0 terms and source hashes. Identical feature vectors are grouped and conflicting labels are removed before partitioning. No duplicate or conflicting features were found. SHA-256 ordering stratified by class yields 576 training, 144 validation and 180 held-out observations. Normalization statistics are fitted on training only. Both logistic models select their regularization from validation balanced accuracy with lower C as the deterministic tiebreaker. The test is same-study, not cross-lot or cross-instrument validation: the upstream data does not identify lots or acquisitions.

| Holdout method | Correct | Accuracy |
| --- | ---: | ---: |
| Seven-feature logistic model | 160/180 | 88.89% |
| Area-only logistic model | 147/180 | 81.67% |
| Majority baseline | 90/180 | 50.00% |

The chosen model (C=0.03) scores 129/144 in validation; the evaluation includes training performance, confusion matrices and split digests. Portable inference matched the training library on all 180 holdout records within 2.23e−16 maximum absolute score difference. The archived weights include all standardization parameters, coefficients and labels, and load without NumPy or scikit-learn.

## Training and reproduction

```sh
curl -fL https://archive.ics.uci.edu/static/public/850/raisin.zip -o raisin-source.zip
python -m pip install -r requirements-training.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python train.py raisin-source.zip replay
sha256sum -c SHA256SUMS
```

[Weights and feature encoding](../../releases/raisin-morph/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/raisin-morph/v0.1.0/verified-run/evaluation.json) · [Example result](../../releases/raisin-morph/v0.1.0/verified-run/example-result.json). Original implementation and weights MIT; input example CC BY 4.0. Changes in lighting, pixel scale, contours or variety can change performance; compare your acquisition pipeline against a separately measured holdout.

[Source](https://github.com/mitty93-lang/StackWeft/tree/b5015a6cef430f48d6901ca94b5dd13e957fd6f0/releases/raisin-morph/v0.1.0) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/b5015a6cef430f48d6901ca94b5dd13e957fd6f0/releases/raisin-morph/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/b5015a6cef430f48d6901ca94b5dd13e957fd6f0/releases/raisin-morph/v0.1.0/verified-run/evaluation.json) · [Download](https://raw.githubusercontent.com/mitty93-lang/StackWeft/b5015a6cef430f48d6901ca94b5dd13e957fd6f0/releases/raisin-morph/StackWeft-raisin-morph-v0.1.0.zip)
