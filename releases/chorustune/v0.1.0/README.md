# ChorusTune v0.1.0

ChorusTune helps acoustic-data reviewers test whether adding labeled recordings actually improves a classifier before replacing it. Summarize previously extracted syllable features, build a separate calibrated candidate, then evaluate both classifiers on complete recordings unseen during fitting or calibration. The result is an explicit retain-base or reviewer-promotion recommendation. The program never deploys, overwrites, or silently swaps a model.

```sh
python chorustune.py summarize real-recording-example.json > recording-summary.json
python chorustune.py predict verified-run/base-weights.json recording-summary.json
python chorustune.py adapt verified-run/base-weights.json verified-run/calibration.json candidate.json --blend 1
python chorustune.py qualify verified-run/base-weights.json candidate.json verified-run/qualification-example.json
python -m unittest discover -v
```

Use the declared 22 normalized MFCC features in UCI order. At least two measured syllables are needed for a complete recording. Qualification inputs contain unique stable `recording_id`, known `label` and `summary` fields. Do not relabel reused recordings with new IDs; the numerical identity of reordered or altered inputs is not inferred. The model does not read waveforms, generate calls, identify individual frogs, report locations, or replace a field biologist.

The actual held-out example retains the base model: both candidates classified 9 of 15 recordings correctly, but adding calibration reduced average recall across the four families. Testing is the point of the workflow, not a guarantee that more samples improve a model.

[Model card](MODEL-CARD.md) · [Source and replay](PROVENANCE.md) · [Frozen qualification](verified-run/qualification-result.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
