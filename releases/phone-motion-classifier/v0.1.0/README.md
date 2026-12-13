# StackWeft Phone Motion Classifier v0.1.0

## About

This CPU model classifies six activities from the 561 sensor features used by the UCI Human Activity Recognition Using Smartphones benchmark: walking, walking up or down stairs, sitting, standing, and lying down. Researchers and software teams can use it to test a reproducible baseline or measure whether a more complex model improves recognition on people excluded from training. It belongs to mobile sensor analytics and activity-recognition model evaluation. The complete weights, feature positions and training code make the result independently checkable and adaptable without a model API.

The input is a **precomputed UCI feature vector**, not a raw sensor recording. It is not a medical, fall detection, or general wearable classification system.

## Quick start

Extract the ZIP and run Python 3.11 or newer. Inference has no external dependencies:

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest discover -q
```

The output is a JSON object with one `activity` string. The example is an actual held-out feature vector; its complete expected result is in `verified-run/example-result.json`. The command exits 2 for invalid input, including the wrong vector width, non-finite values, or unsupported model metadata.

## Training and evaluation

Install the pinned training dependencies and obtain the [original UCI ZIP](https://archive.ics.uci.edu/static/public/240/human+activity+recognition+using+smartphones.zip). Pass the unchanged outer ZIP:

```sh
python -m pip install -r requirements-training.txt
python train.py human-activity-recognition.zip reproduced
```

For byte-level replay, use the recorded software versions and a single BLAS thread. Measure on the official nine-person holdout after choosing feature count using four group-disjoint folds among the 21 training participants. The model consumes normalized UCI features in the original order; preprocessing statistics are folded into the exported coefficients. The model card and `verified-run/evaluation.json` explain the baseline, compact weights, and observed results. Real-world sensor positioning and cross-device performance were not measured.

Project attribution: **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.** Source and weights: MIT. See DATA-NOTICE for source data and derived-sample terms.
