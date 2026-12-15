# ReleaseGate v0.1.0

Review a proposed change between two approved versions of the same classification model. ReleaseGate verifies both model packs and the original labeled holdout, runs inference itself, measures latency and memory allocations, and records a PASS or HOLD decision in a local change register. It does not deploy or promote weights.

## Quick start

Extract this ZIP and run with Python 3.10+:
```sh
python releasegate.py gate healthy.json models/sparseloom-comparison models/sparseloom-published sl-source.zip changes.sqlite
python releasegate.py gate regression.json models/sparseloom-published models/sparseloom-comparison sl-source.zip changes.sqlite
python releasegate.py verify-register changes.sqlite
python -m unittest discover -v
```

The healthy direction matches 225 of 237 labels versus 222 for the prior comparator. The reverse correctly returns HOLD for losing accuracy. Codes: 0 PASS, 3 valid HOLD, 2 invalid evidence without an appended decision. The reported resource values can vary; a heavily loaded system can trigger a resource HOLD even when quality passes.

The policy pins the two package manifests, the corpus and the exact original holdout. It fixes minimum per-class support, maximum accuracy and per-class recall loss, p95 batch latency and peak traced Python allocation. Metrics count distinct originally held-out rows; each class's support and relative recall are shown. Eleven resident-score timings give nearest-rank p95; allocation is measured separately and is not process RSS. The local register is not a signature: retain the latest returned head outside the SQLite file and use `verify-register changes.sqlite --expected-head HEAD_SHA256` to detect truncation or a complete rewrite. Internal verification alone cannot detect a consistent removal of the latest entries.

This implements the local evidence-backed model-change decision variant of SW-15-02. It complements saved-prediction review by recomputing both approved SparseLoom models on a label-pinned cohort. It does not establish deployment or legal authorization, and creates no new model registry entry. Sources and limits: [provenance](PROVENANCE.md). Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
