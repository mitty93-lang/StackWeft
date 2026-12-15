# PhaseDesk gesture-phase model v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

**What it does:** Suggests one phase code for an existing processed gesture frame to help a lab triage annotations. This is a complete fixed-task 36-tree ExtraTrees model, exported as portable data-only JSON with standard-library scoring. It takes a documented 32-feature vector in the UCI processed column order and does not identify a person or infer identity. It never writes final review labels.

**Evidence:** A fit of 7,322 authentic processed frames from two participants was tested on all 2,551 processed frames from a third participant, excluded from training. The labels are the archive’s published research annotations. The portable forest matched all native scikit-learn predictions. The forest classified 1,207/2,551 frames correctly (47.31%), versus 651/2,551 (25.52%) for the fit-majority baseline. Macro F1 was 0.44657 versus 0.08132. Within the one held-out participant, the two clips scored 542/1,107 and 665/1,444 (macro F1 0.47060 and 0.42229). Per-phase supports and recalls are in `out/evaluation.json`.

**Limits:** This result covers one held-out person, not 2,551 independent people. Frames within the same clip are dependent. The result does not establish generalization across people, collection conditions or other extraction pipelines. Reviewers see neither the model suggestion nor the other reviewer’s vote in their packets. Use authentic independently reviewed held-out data for any new setting. This is not suitable for surveillance, tracking, consequential assessments or final automatic labeling.

Training uses the processed subsets of Madeo, Wagner and Peres (2013), UCI Gesture Phase Segmentation, https://doi.org/10.24432/C5Z32C ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Weights and derived evidence retain UCI credit. Original software is MIT. See [README](README.md) for CLI and exact fit replay.
