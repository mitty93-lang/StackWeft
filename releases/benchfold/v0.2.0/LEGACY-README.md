# BenchFold v0.1.0

BenchFold gives instructors and researchers a reproducible chronological comparison of three penguin morphology classifiers. It selects a feature set on 2008 observations, then reports methods on untouched 2009 records. Use it to study what simple baselines reveal before claiming a new model improves.

    python benchfold.py train data/penguins.csv replay
    python benchfold.py predict verified-run/weights.json verified-run/example.json
    python -m unittest -v

The included measured rows, splits, fitted parameters, and replay outputs work offline. This is a benchmark for recorded adult morphology rather than an animal-identification service.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
