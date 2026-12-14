# InteropMint Seeds model v0.1.0

**What it does.** Labels seven measured geometry columns from a wheat kernel as Kama, Rosa or Canadian. This small original trained model is an example of portable offline ONNX handoff with SPDX evidence rather than a commercial crop-identification or quality certification system.

**Inputs, in order.** Area, perimeter, compactness, kernel length, kernel width, asymmetry coefficient, kernel groove length, using the conventions of the source study. **Outputs.** One class index per row in native ONNX (0 Kama, 1 Rosa, 2 Canadian); the CLI renders the label.

**Training.** 210 measured rows; sort SHA-256 of feature vectors within each class, train on the first 50, hold out the remaining 20. Distinct input vectors are enforced. The model uses train-only class centroids and training standard deviations. Affine scores reproduce nearest-centroid squared distances after dropping a class-independent term.

**Evaluation.** 54/60 top-1 (90%), compared with 51/60 (85%) using area only and 20/60 (33.3%) using a majority guess. An independently computed squared-distance rule agreed with the native ONNX reference on all 60 held-out rows. There is no new-farm or independent-season test.

**Complete assets.** [Native trained ONNX](../../releases/interopmint/v0.1.0/verified-run/model.onnx), [readable trained weights](../../releases/interopmint/v0.1.0/verified-run/weights.json), [results](../../releases/interopmint/v0.1.0/verified-run/evaluation.json), [SPDX record](../../releases/interopmint/v0.1.0/verified-run/model.spdx.json), and [source data & license](../../releases/interopmint/v0.1.0/PROVENANCE.md).

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
