# CohortProof v0.1.0

CohortProof lets a model-risk reviewer replay one public historical credit-risk benchmark and inspect aggregate calibration, ranking, and subgroup errors against simple baselines. It identifies where an overall gain hid worse error in one cohort. The release does not take financial decisions or emit account-level predictions.

This is the offline historical model-validation subset of StackWeft SW-22-02, Risk analytics. It is not a credit-screening or live lending tool. The public entry point accepts only the exact licensed historical data archive. Only aggregates and complete fitted coefficients are distributed. Protected attributes, credit limit and identifiers are not scored. That restriction does not establish fairness or remove all proxies.

## Try it

Use Python 3.10+ for the built-in local numerical test. It evaluates two fixed cohort-centroid expressions and verifies portability; a probability at a centroid is not a cohort average. It does not verify the whole benchmark.

    python -B verify.py
    python -B -m unittest discover -v

To replay the full historical benchmark, obtain the version-pinned [UCI workbook archive](https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip), verify SHA-256 56c885f84457f6680f8438f02bfcdac9579323d8a94465ee5f26e32baa727602, and use the pinned dependencies in a Python 3.12 environment:

    python -m pip install -r requirements-replay.txt
    python -B benchmark.py replay source.zip out/weights.json
    python -B benchmark.py fit source.zip independent-fit

Compare the replay with out/evaluation.json. Compare the four independent-fit files byte-for-byte with out/. For cross-platform fit replay, use one OpenBLAS thread and the same pinned dependency versions. Documentation, thresholds and quiet aggregate outputs are included. No original borrower row, protected demographic column, or account identifier is bundled.

See [the model card](MODEL-CARD.md) for evidence and its limits. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code MIT.
