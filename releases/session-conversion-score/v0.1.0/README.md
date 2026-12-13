# StackWeft WeftCart Session Score v0.1.0

## About

WeftCart Session Score is a reproducible benchmark for analysts comparing purchase-session models. It takes six aggregate navigation counts and durations and estimates a conversion score using an inspectable table of fitted feature bins. It is built for retrospective model comparison and offline analytics. The full weights and training code let users replay the comparison and see exactly how the score is formed.

## Quick start

Extract the ZIP and run with Python 3.11+:

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest discover -q
```

The first command prints a JSON record with a numeric `conversion_score`. The sample is a real held-out row stripped to the six supported features. The exact expected output is in `verified-run/example-result.json`.

## Inputs and evaluation

Use the six field names and units in the included example: administrative, informational and product-related page counts and durations. Durations are seconds and counts are non-negative whole numbers. Inference does not use page revenue, browser, operating system, region or traffic type. It scores full-session aggregates rather than predicting partway through a visit.

The split uses February–August for training, September–October for validation and November–December for testing. The trainer removes earlier duplicates of feature vectors observed in later splits. It selects bin count by validation Brier score, compares the released model with a log-linear model and a constant baseline, and checks the effect of integer coefficient quantization. The [model card](MODEL-CARD.md) documents measured performance.

To reproduce training, install `requirements-training.txt` and obtain the [original UCI archive](https://archive.ics.uci.edu/static/public/468/online+shoppers+purchasing+intention+dataset.zip). With a single BLAS thread, run `python train.py online-shoppers.zip reproduced`. Source and model: MIT. See DATA-NOTICE for the data terms.

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**
