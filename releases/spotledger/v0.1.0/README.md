# SpotLedger v0.1.0

SpotLedger gives an AI instructor or learner a runnable assessment of probability calibration, review-budget tradeoffs and model baselines. It trains and ships a full categorical model from archived solar observations, exports a prediction task with stable case identifiers, then grades a prediction file against the frozen answer set. Review ordering and the calibration buckets can be reproduced without an account or network access.

This implements a focused hands-on machine-learning training capability in StackWeft SW-20-06, represented by [Kaggle's Intro to Machine Learning SWO-0156](https://www.kaggle.com/learn/intro-to-machine-learning). The exercise and grading code are original, with no copied course material or certification claim.

## Run the assessment

Python 3.10+, standard library only:

    python spotledger.py predict verified-run/weights.json verified-run/challenge.json predictions.json
    python spotledger.py grade verified-run/challenge.json predictions.json verified-run/truth.json report.json --budget 47
    python oracle.py predictions.json verified-run/truth.json report.json
    python spotledger.py train data/flare.data2 rebuilt
    python -m unittest discover -v

Try supplying your own complete prediction file with every challenge ID exactly once, a finite probability from zero to one, and the published challenge digest. The grading report records probability error, observed positives by calibration bucket, and how many real positives are in the confidence-ranked review set. Missing predictions, duplicates, stale inputs, and excessive review budgets are rejected without writing a report. The public answer key makes this a training exercise rather than a blind certification exam.

[Model card](MODEL-CARD.md) · [Actual measured source](PROVENANCE.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
