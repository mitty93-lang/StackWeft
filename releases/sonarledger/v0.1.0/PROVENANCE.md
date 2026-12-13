# Measured source and exact training

Freire, A., Veloso, M., & Barreto, G. (2009). [Wall-Following Robot Navigation Data](https://doi.org/10.24432/C57C8W), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Data are real SCITOS G5 ultrasound records from an indoor route. The example preserves four official original held-out measurements, one per class, with LF line endings. Predictive class identifiers are descriptive renamings of the published originals; the optional reference column does not enter scoring.

1. [Download the exact UCI source ZIP](https://archive.ics.uci.edu/static/public/194/wall+following+robot+navigation+data.zip) (954,168 bytes, SHA-256 `7c1a3838be678585570fa7fa675217ee626b3aa277bb187dde627418b5e95ed2`).
2. Run `python sonarledger.py train /path/to/archive.zip --out reproduced`. It verifies the source ZIP and the raw 24-channel member `sensor_readings_24.data` SHA-256 `6e9728dedef8b35e31ba0be11aea85aa53bd248ab33652777df81b95a4cc8c00` before training.
3. Compare `reproduced/weights.json` and `reproduced/evaluation.json` with the packaged files in `verified-run/`. Training uses only Python standard library and deterministic ordering; the complete trained tree and report are serialized as canonical JSON.

Exact duplicate filtering compares vectors in the already-consumed splits before scoring. Duplicate observations within one partition can still reflect the same robot and scene. Unknown hardware, environments and operating systems are not qualified for actuation. Packaged failure-path tests alter real examples only to exercise validation.
