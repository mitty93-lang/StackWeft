# CanopyTrace | Forest-cover classifier v0.1.0

## About

CanopyTrace estimates one of seven forest-cover classes from ten terrain and hillshade measurements. Forestry students, ecologists and GIS researchers can use it to inspect class trade-offs, replay a terrain baseline, and compare their own models on the same split. This release includes the entire decision tree and standard-library inference code, so people can inspect every split without a service or GPU.

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**

## Quick start

Open the downloaded ZIP and run from its extracted directory with Python 3.11+:

```sh
python inference.py verified-run/example.json
```

Expected output: `{"class_id": 7, "cover_type": "Krummholz"}`. Use the ten named features from the example, with distance fields in meters, slopes and aspects in degrees, and hillshade on the 0–255 scale. A JSON array of up to 10,000 rows returns one result per row.

## Training and measured results

[UCI Covertype](https://doi.org/10.24432/C50K5N) is attributed to Jock Blackard and distributed under CC BY 4.0. See [data notice](https://github.com/mitty93-lang/StackWeft/blob/6a4d37b212a45a6edfe84cb3225cf9dd6af33ce0/releases/forest-cover-classifier/v0.1.0/DATA-NOTICE.md). The split contains 371,847 training rows, 92,962 validation rows, and 116,203 held-out rows. Near neighbors can be geographically related; this is a stratified holdout of the same Colorado study collection, not a geographic transfer test. The ten measurements exclude wilderness-area and soil-type indicators. The test split uses seed 2079; the training/validation split uses seed 2080. The pre-split pipeline removes exact feature duplicates and ambiguous labels.

| Held-out method | Balanced accuracy | Correct |
| --- | ---: | ---: |
| CanopyTrace tree | 77.70% | 70,539 / 116,203 |
| Gaussian naïve Bayes | 46.34% | 73,252 / 116,203 |
| Majority class | 14.29% | 56,661 / 116,203 |

Balanced accuracy is the average per-class recall. The tree represents uncommon classes better overall, but Gaussian naïve Bayes made more correct predictions across all rows. The initial tree scored 45.02% on validation; the selected balanced 352-leaf tree scored 77.48% on validation and 79.58% on training. Use the results to compare classifiers in this study; field use in a new region needs geographically held-out data.

## Artifacts and reproduction

- [Complete weights](https://github.com/mitty93-lang/StackWeft/blob/6a4d37b212a45a6edfe84cb3225cf9dd6af33ce0/releases/forest-cover-classifier/v0.1.0/verified-run/weights.json), SHA-256 `95e690ad4679ba1bb182def746294071baaf4b1f7cf4d2daca14118158b488ed`
- [Evaluation and split hashes](https://github.com/mitty93-lang/StackWeft/blob/6a4d37b212a45a6edfe84cb3225cf9dd6af33ce0/releases/forest-cover-classifier/v0.1.0/verified-run/evaluation.json), [training code](https://github.com/mitty93-lang/StackWeft/blob/6a4d37b212a45a6edfe84cb3225cf9dd6af33ce0/releases/forest-cover-classifier/v0.1.0/train.py), and [inference](https://github.com/mitty93-lang/StackWeft/blob/6a4d37b212a45a6edfe84cb3225cf9dd6af33ce0/releases/forest-cover-classifier/v0.1.0/inference.py)
- CPU training with NumPy 2.3.5 and scikit-learn 1.8.0; the full portable tree uses 703 nodes with ten-input encoding in source. Two independent runs regenerated identical weights and evaluation. Portable inference matched scikit-learn on all 116,203 held-out records.
- Download the [UCI archive](https://archive.ics.uci.edu/static/public/31/covertype.zip). Install requirements from `requirements-training.txt`, then run `python train.py covertype.zip rerun`. Verify ZIP members with `sha256sum -c SHA256SUMS`; run `python -m unittest -v` for packaged inference and verification tests.

Original implementation and complete tree: MIT. UCI Covertype data and the extracted sample retain CC BY 4.0.

[Download complete model ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/6a4d37b212a45a6edfe84cb3225cf9dd6af33ce0/releases/forest-cover-classifier/StackWeft-forest-cover-classifier-v0.1.0.zip)
