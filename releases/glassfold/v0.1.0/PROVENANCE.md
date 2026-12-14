# GlassFold provenance and replay

B. German (1987), [Glass Identification](https://doi.org/10.24432/C5WW2P), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The benchmark consists of recorded refractive index and eight measured oxide concentrations, not simulated samples. Original identifiers are dropped. Outbound scorecard IDs are SHA-256 of canonical measurement vectors solely to demonstrate input partition reconciliation; weights contain standardized real fit/development measurements.

```sh
curl -fL 'https://archive.ics.uci.edu/static/public/42/glass+identification.zip' -o source.zip
python glassfold.py train source.zip replay
cmp verified-run/weights.json replay/weights.json
cmp verified-run/evaluation.json replay/evaluation.json
cmp verified-run/scorecard.json replay/scorecard.json
```

Upstream SHA-256: `499c07a17115bf63100bb19cc1fdefad7f464bf5dc2b168930fa2071fd6b6e65`. `train` requires a nonexistent output directory. Python 3.12 standard library was used for release replay. Calibration follows the finite-sample split conformal rank described in [Angelopoulos & Bates](https://arxiv.org/abs/2107.07511), with nonconformity score 1 minus the probability-like class vote. The engine includes ties at the threshold and returns every declared label when the requested rank exceeds the observed calibration sample. Under drift or nonexchangeability, read measured holdout counts as historical evidence rather than a deployment guarantee.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
