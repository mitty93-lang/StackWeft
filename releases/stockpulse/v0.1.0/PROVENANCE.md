# Exact source and training

Tan, J. (2014). [Sales Transactions Weekly](https://doi.org/10.24432/C5XS4Q), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The panel records purchased quantities for 811 product codes across 52 ordered weeks. The bundled sample preserves four products' original W0–W40 counts; changes are limited to the subset and line endings. Tests alter actual sampled rows only to exercise validators. No generated rows train the model.

1. Download the [pinned UCI ZIP](https://archive.ics.uci.edu/static/public/396/sales+transactions+dataset+weekly.zip) (317,571 bytes, SHA-256 `dededa20f199af8f2bb96184bb1696befda902849a700bde283fe763afc90ba9`).
2. Run `python stockpulse.py train /path/to/source.zip --out reproduced`. Source CSV `Sales_Transactions_Dataset_Weekly.csv` is enforced by SHA-256 `6f939a928c04820bc291a6184f4f1d0be694b8de58d949e808852804f25969c3`.
3. Compare `weights.json` and `evaluation.json` in `reproduced` against `verified-run/`. CLI uses only normal Python standard library and canonical JSON.

The selected lookback and shrinkage were eight prior weeks and strength one. Buckets use recent purchase frequency, positive size and trailing zeros; the output is an expected unit count and need not be an integer. Benchmark compares a simple carry-forward, the four-week mean, and a 12-week Croston SBA fit computed per row from its recorded history only. No external transaction record or purchasing system is used.
