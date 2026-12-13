# SonarLedger model card

**Purpose:** educational, offline classification and QA for already-recorded indoor wall-following traces. **Input:** 24 SCITOS G5 ultrasonic measurements in the published order. **Output:** descriptive movement-pattern classes, training-support flags and vote gap. The released model, including fitted tree thresholds and leaf votes, takes 4,270 bytes as uncompressed canonical JSON. Inference is standard-library Python; no embedded deployment or latency benchmark was conducted.

5,456 recorded rows are in file order. Fit used rows 1–3,200; development used rows 3,321–4,200; test used rows 4,321–5,456. Both gaps exclude 120 rows. We checked exact feature overlap between the fit, development and test partitions and found no cross-partition duplicates. Selection considered four depth/minimum-leaf recipes using development macro F1, then refit on the 4,080 fit/development records. The held-out rows were not used in selection or refitting.

| Model | Correct / 1,136 | Macro F1 |
| --- | ---: | ---: |
| Depth-seven tree | 1,094 | 0.95160697 |
| Standardized nearest centroid | 643 | 0.54118000 |
| Training majority class | 467 | 0.14566438 |

These results cover the same robot and room. Source documentation describes four rounds but does not expose verified boundary IDs for this split. It is a file-order holdout, not a separate robot, route or environmental validation. The metrics are raw classifier results, not performance conditioned on the review heuristics. [TensorFlow Lite Micro](https://github.com/tensorflow/tflite-micro) is an example of the broader category of local inference; no firmware/API compatibility or parity is claimed.

[Reproduction](../../releases/sonarledger/v0.1.0/PROVENANCE.md) · [Full model](../../releases/sonarledger/v0.1.0/verified-run/weights.json) · [Measured score and confusion matrices](../../releases/sonarledger/v0.1.0/verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Software and trained parameters MIT; recorded data and four-row excerpt CC BY 4.0.
