# SparseLoom v0.1.0

Fit, save and reuse a classifier for sparse integer features without densifying the dataset or installing a model runtime. SparseLoom offers Bernoulli presence, multinomial count and complement count architectures. It writes bounded data-only JSON, validates dimensions before scoring, and can pin the exact artifact by SHA-256.

    python sparseloom.py predict verified-run/weights.json verified-run/fixture.json
    python sparseloom.py fit data/fit-example.json custom-weights.json --method bernoulli
    python sparseloom.py predict custom-weights.json verified-run/fixture.json

Requires Python 3.10 or newer. Training data declares feature_width and rows; each row has a label and an ordered list of [feature index, positive count] pairs. Prediction rows contain the feature-pair lists without labels. Indices are zero-based and repeated, out-of-range, unsorted, non-integer or malformed features are rejected. Fit refuses overwriting an existing model. Scores are relative within a trained classifier, not probabilities or comparable across artifacts. The tiny fit-example demonstrates your own workflow using genuine corpus vectors; use the distributed complete model for benchmark replay.

StackWeft SW-06-02, [Apache Spark MLlib Naive Bayes](https://spark.apache.org/docs/latest/ml-classification-regression.html#naive-bayes) SWO-0022 feature reference. SparseLoom is a single-process Python fit/export/predict architecture subset, not Spark compatibility or distributed learning.

[Model card](MODEL-CARD.md) · [Corpus and full training replay](PROVENANCE.md)
