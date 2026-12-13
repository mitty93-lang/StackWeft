# GestureBench model card

**Task:** distinguish six observed patterns in historical EMG windows from a MYO bracelet: rest, fist, wrist flexion, extension, radial and ulnar deviations. **Input:** 24 per-window summaries: eight channel log RMS features, eight relative channel amplitude shares, eight log mean absolute successive changes. **Output:** descriptive pattern, runner-up and small-gap review cue. The source labels do not become commands. Device interfaces, involuntary movements, medical performance and suitability for real accessibility users are untested.

## Real participant holdout

Use a fixed subject-code hash to partition 36 people: 24 fit (7,303 windows), six development (1,945) and six final holdout (2,022). Windows are nonoverlapping 128-record slices within each original same-label run, with resets on clock discontinuities. Ignore source unmarked and optional seventh-class rows. One malformed source row was discarded and reset the window under the pinned ingest. No exact feature vectors crossed from the fit/development training data into the final test. The full refit uses 9,248 windows, and no holdout person appears in it. Windows from the same individual are correlated.

| Method | Correct / 2,022 | Macro F1 |
| --- | ---: | ---: |
| Full-feature standardized centroid, selected on development | 1,679 | 0.82473636 |
| Amplitude-only standardized centroid | 1,601 | 0.78453585 |
| Training majority class | 341 | 0.04810269 |

These figures score raw model choices before review cues. The difference in class scores is not a probability. Use additional tests with the intended people, equipment and context before using estimates to drive an accessibility workflow; this release sends no device instructions.

[Exact data and training](../../releases/gesturebench/v0.1.0/PROVENANCE.md) · [Complete fitted weights](../../releases/gesturebench/v0.1.0/verified-run/weights.json) · [Exact evaluation](../../releases/gesturebench/v0.1.0/verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original software and fitted summary model MIT; upstream data and measured aggregate example CC BY 4.0.
