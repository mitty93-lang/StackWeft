# StoryGauge v0.1.0

## About

StoryGauge scores whether an article in a historical news dataset reached at least 1,400 shares using eight basic features, such as headline length, link count, and number of images. Researchers and publishers can replay an auditable benchmark or compare ranking methods without submitting content to a service. It includes every weight, the original training and inference code, and a real held-out example. It does not analyze article text.

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**

## Quick start

With Python 3.11+, open a terminal in the extracted model ZIP and run:

```sh
python inference.py verified-run/example.json
```

Expected output: `{"historical_share_score": 0.64166388}`. Supply the eight numeric fields in the example. Token length may be fractional; other fields are nonnegative counts. A JSON array accepts up to 10,000 records.

## Model and evaluation

This logistic model uses log-standardized counts and threshold features built solely from training data. The deployed model stores 36 integer coefficients scaled by 100,000. Selection used average precision on the validation period. The first, middle, and latest periods held 23,452, 6,964, and 8,507 distinct observations. Same-day groups stay together and exact input duplicates retain the earliest observation. The latest period was held out until model selection.

| Method | Train AP | Validation AP | Holdout AP | Holdout AUROC |
| --- | ---: | ---: | ---: | ---: |
| StoryGauge | 0.62093 | 0.62305 | 0.56712 | 0.59056 |
| Log-linear | 0.60333 | 0.62098 | 0.56343 | 0.59216 |
| Constant prevalence | 0.54750 | 0.54624 | 0.48160 | 0.50000 |

The tree-free 36-coefficient model ranks modestly better by average precision; the log-linear baseline ranks slightly better by AUROC. The model learns a historical Mashable-only snapshot with unequal observation ages. Its outputs are historical benchmark scores, not forecasts of shares or comparisons between publishers.

## Data and reproducibility

[UCI Online News Popularity](https://doi.org/10.24432/C5NS3V) is CC BY 4.0. See [data notice](https://github.com/mitty93-lang/StackWeft/blob/9cc2bec119c148f3a21eb73f55267c1c9bd9d316/releases/article-engagement-score/v0.1.0/DATA-NOTICE.md). Two CPU runs reproduced identical weights, split digests, evaluation and inference fixture. Download the [original UCI archive](https://archive.ics.uci.edu/static/public/332/online+news+popularity.zip), install `requirements-training.txt`, and run `python train.py news.zip regenerated`.

- [Complete weights](https://github.com/mitty93-lang/StackWeft/blob/9cc2bec119c148f3a21eb73f55267c1c9bd9d316/releases/article-engagement-score/v0.1.0/verified-run/weights.json), SHA-256 `18a6e0f8a9e5f99e409ccb367fdd50dfd7ba6b9c4cd9664db41bac05136e5843`
- [Evaluation, cutoffs and split digests](https://github.com/mitty93-lang/StackWeft/blob/9cc2bec119c148f3a21eb73f55267c1c9bd9d316/releases/article-engagement-score/v0.1.0/verified-run/evaluation.json), [training](https://github.com/mitty93-lang/StackWeft/blob/9cc2bec119c148f3a21eb73f55267c1c9bd9d316/releases/article-engagement-score/v0.1.0/train.py), [inference](https://github.com/mitty93-lang/StackWeft/blob/9cc2bec119c148f3a21eb73f55267c1c9bd9d316/releases/article-engagement-score/v0.1.0/inference.py)
- Run `python -m unittest -q` for package checks and `sha256sum -c SHA256SUMS` for file integrity.

[Download complete model ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/9cc2bec119c148f3a21eb73f55267c1c9bd9d316/releases/article-engagement-score/StackWeft-article-engagement-score-v0.1.0.zip)
