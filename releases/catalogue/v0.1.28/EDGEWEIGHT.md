# EdgeWeight v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## About

For teams fitting a trained affine-model layer into an on-device storage budget, EdgeWeight makes smaller weights and checks what the compression changes before deployment. It accepts a local JSON matrix, writes portable per-output 8-bit codes, and compares resulting logits and winning outputs against the uncompressed model on recorded input vectors. The MIT-licensed code is inspectable and runs without a framework, network service, device or accelerator.

## Quick start

Python 3.10+, no packages required. Use separate input and output filenames.

```sh
python edge_weight.py pack drive-affine.json > packed.json
python edge_weight.py predict packed.json drive-samples.json
python edge_weight.py qualify drive-affine.json packed.json drive-samples.json --max-error 2 --min-agreement 1 --max-ratio .4
python -m unittest discover -v
```

The included measured example gives 11 scores, keeps the same winning output and reports about 0.160 maximum logit error. A qualification budget failure prints its receipt and exits 2; invalid input exits 1. Successful commands exit 0.

## Formats and limits

Input model is `{"schema":"stackweft.edgeweight.affine.v1","weights":[[...],...],"bias":[...]}`. Rows represent outputs and columns match input features. Bias and scales remain float; input is an array of equally sized vectors in model-ready units, including any upstream normalization. Outputs of `predict` are logits, not probabilities. Exact winner ties favor the first output.

Each output row has its own positive scale. Its normalized weights are rounded and clamped to -127 through +127. Codes are packed as signed bytes and base64-encoded. The packed file has a canonical-content SHA-256 and reference float model digest. The digest checks consistency, not authorship. Compare deployment decisions on a representative evaluation set and include the target's own performance evidence; the tool does not convert neural-graph formats or measure CPU speed. Inputs are limited to 16 MiB, 500,000 weights, 25,000 samples and 20 million multiply terms per comparison.

## Measured replay

The included fixture derives from the [archived DriveSignature model](https://github.com/mitty93-lang/StackWeft/tree/be4d30123cbb3d69bde31ab0364f853bfa86887f/releases/drive-signature/v0.1.0) and its first measured UCI holdout feature vector, scaled with the archived training-only means and scales. DriveSignature weights are MIT. The [Dataset for Sensorless Drive Diagnosis](https://doi.org/10.24432/C5VP5F) is credited to Martyna Bator and the UCI Machine Learning Repository under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); the vector is transformed (standardized). The package does not include a copy of the full dataset.

Fetch the original [UCI archive](https://archive.ics.uci.edu/static/public/325/dataset+for+sensorless+drive+diagnosis.zip) and original [DriveSignature weights](https://raw.githubusercontent.com/mitty93-lang/StackWeft/be4d30123cbb3d69bde31ab0364f853bfa86887f/releases/drive-signature/v0.1.0/verified-run/weights.json). Then run `python drive_benchmark.py uci-drive.zip weights.json`. The replay verifies exact source and split and compares 11,000 historical holdout vectors; outputs agree on 10,847 (98.61%). The 528 integer coefficient bytes replace 4,224 float64 coefficient bytes; the complete packed JSON uses 13.57% of the canonical float model JSON. Max absolute logit change was 1.272, mean change 0.1024. This checks numerical agreement, not condition-label accuracy, physical model safety or speed.
