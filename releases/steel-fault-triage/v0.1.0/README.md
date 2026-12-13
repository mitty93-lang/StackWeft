# StackWeft Steel Fault Triage v0.1.0

## About

The model proposes one of seven steel-surface defect categories from 27 precomputed measurements and marks low-margin predictions for review. Inspection teams and researchers can use it to reproduce a benchmark, compare baseline methods or prototype a backlog triage interface. It fits industrial quality-control analytics, downstream from measurement and defect detection. The source and full model are public so reviewers can replay the evaluation or adapt the decision threshold without needing a hosted service.

This model does not find defects in images. It expects the feature order and measurement convention in the source UCI data. It has not been qualified to approve, reject, or route real production lots.

## Quick start

From the extracted release, run on Python 3.11+:

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest discover -q
```

The output includes a proposed class, a vote margin and a decision of `ranked` or `review`. The bundled real sample's exact result is in `verified-run/example-result.json`. The margin is the difference between the two leading vote shares, not a calibrated probability. `--min-margin` overrides the default 0.10 threshold; input errors exit 2.

## Training and validation

Install `requirements-training.txt` and download the [original UCI archive](https://archive.ics.uci.edu/static/public/198/steel+plates+faults.zip). Then run:

```sh
python -m pip install -r requirements-training.txt
python train.py steel-plates-faults.zip reproduced
```

The training script pins the archive digest, treats feature vectors as unique groups after float32 conversion, excludes conflicting duplicate labels, and chooses among three forest sizes on a distinct validation split. No raw images, lot IDs, or plant IDs are in the release. The supplied data does not identify production lots for a lot-level holdout. Use the independently recorded split digests, confusion matrices and ranking counts to evaluate failure modes.

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.** MIT for original source and weights. See DATA-NOTICE for the source and example data.
