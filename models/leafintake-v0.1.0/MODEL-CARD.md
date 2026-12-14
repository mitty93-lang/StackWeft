# LeafIntake specimen label review model v0.1.0

Input: fourteen numeric shape and texture features from the UCI Leaf source format. Output: suggested class ID and uncalibrated standardized squared distance, for steward triage only. No images, clinical/toxicity identification, or out-of-source field accuracy claim.

The deterministic per-class feature hash splits 340 measured records into 220 for training, 60 for calibration and 60 for final evaluation. The weights contain all class centroids and training-only scales. The separate calibration split fixes the 90th-percentile nearest-centroid distance threshold. This distance flags unusual rows rather than measuring prediction confidence.

On the 60 held-out measurements, the full fourteen-feature model matched 39 labels (65%) versus 30 (50%) with the first six shape features. The distance rule flagged 8/60, regardless of label agreement. Validate terms and labels with the source and an appropriately qualified reviewer before releasing a dataset outside this example.

[Complete weights](../../releases/leafintake/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/leafintake/v0.1.0/verified-run/evaluation.json) · [Measured source](../../releases/leafintake/v0.1.0/PROVENANCE.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
