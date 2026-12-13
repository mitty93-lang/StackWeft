# Exact data and training

Banos, O., Garcia, R., & Saez, A. (2014). [MHEALTH](https://doi.org/10.24432/C5TW22), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Related publications: Banos et al., *mHealthDroid: a novel framework for agile development of mobile health applications*, IWAAL (2014); Banos et al., [*Design, implementation and validation of a novel open framework for agile development of mobile health applications*](https://doi.org/10.1186/1475-925X-14-S2-S6) (2015). The study captured real physical activities from ten volunteers. Training uses only original columns 15–20 and the reference activity label. Chest, ankle, ECG and magnetometer inputs are not interpreted as numbers, stored, or exported by the model. Source anonymous subject numbers are used only to form partitions.

1. [Download the pinned UCI source ZIP](https://archive.ics.uci.edu/static/public/319/mhealth+dataset.zip), 75,567,983 bytes, SHA-256 `16ad0ce709f3f00df18f348610d15bce0884b79e2143f57f446493673f02b8e0`.
2. Run `python motiondeck.py train /path/to/source.zip --out reproduced`. The trainer validates the full archive and official set of ten subject recordings.
3. Compare `reproduced/weights.json` and `reproduced/evaluation.json` with `verified-run/`. Real source windows are summarized into ordered wrist-motion features; the five-window fixture removes participant codes and contains aggregates only. No raw volunteer recordings are redistributed. Tests alter real examples only when exercising validation.

A feature audit expects data already in compatible units, sample cadence and axis order. This release performs no cross-device calibration and does not reconstruct raw personal recordings from the summaries.
