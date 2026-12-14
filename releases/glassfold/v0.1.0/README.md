# GlassFold v0.1.0

GlassFold tells developers how often a classifier's list of plausible labels contains the right answer, and how long that list tends to be. Use it to see whether a score threshold is useful before you make an application rely on one prediction. It reads saved scores for any multiclass model; no API, network call, or framework is needed to evaluate them.

```sh
python glassfold.py evaluate verified-run/scorecard.json
python glassfold.py predict verified-run/example.json
python -m unittest discover -v
```

The first command reports a calibrated threshold, held-out set coverage, set sizes, top-label accuracy and per-label counts. The second runs the bundled complete glass composition model. On 32 measured holdout examples, its first choice was correct 23 times. Its shortlists contained the recorded class 30 times and averaged 1.75 labels. The benchmark is for historical research and evaluation only, not specimen matching, evidentiary use, or materials certification.

**Use your own scores.** Submit JSON with `labels` (unique strings), `coverage` (a number strictly between 0 and 1), plus nonempty `calibration` and `test` arrays. Each item has a unique `id`, true `label`, and a `scores` object keyed by every label, nonnegative and summing to one. Choose scores using only previous training and tuning data. Keep duplicate objects, people or sessions together before assigning cases to the split. The tool catches repeated case IDs but cannot infer whether differently keyed cases are related. A tiny calibration set can legitimately produce all labels.

[Model card](MODEL-CARD.md) · [Full weights](verified-run/weights.json) · [Benchmark metrics](verified-run/evaluation.json) · [Open source data and training](PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
