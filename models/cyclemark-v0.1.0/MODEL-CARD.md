# CycleMark v0.1.0
## About
CycleMark estimates published relative CPU performance (PRP) in the historical UCI Computer Hardware benchmark from six hardware descriptors. Use it to reproduce a model comparison on hardware vendors absent from training. It is a historical benchmark; the data do not represent modern compute capacity.
## Quick start
Run `python inference.py verified-run/example.json` with Python 3.10+. It prints estimated PRP and flags descriptors outside the training ranges. The example predictors come from one measured holdout record; inference works offline using the full weights in `verified-run/weights.json`.
## Evidence and data
Jacob Feldmesser, Computer Hardware (1987), UCI Machine Learning Repository, DOI [10.24432/C5830D](https://doi.org/10.24432/C5830D), CC BY 4.0. There are 209 rows and 30 distinct vendors. The fixed vendor-disjoint split contains 109 fit, 46 validation and 54 holdout rows. Validation chose a ridge coefficient of 10 before retraining on fit and validation. Holdout MAE was 40.3436 PRP versus 94.6111 for the median baseline; RMSE was 67.2563 versus 151.4187. Vendor, model name and source-provided estimated performance (ERP) are excluded from predictors.
## Reproduction and scope
Six predictors: MYCT ns, MMIN/MMAX/CACH kB, CHMIN/CHMAX channels. Fetch the [original UCI archive](https://archive.ics.uci.edu/static/public/29/computer+hardware.zip), install `requirements-training.txt`, and run `OPENBLAS_NUM_THREADS=1 python train.py computer-hardware.zip --out replay`. Both the archive and raw member are SHA-256 pinned. Code and full weights are MIT; the original dataset is obtained separately. Historical samples are small and the unit is PRP.
Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

[Source](https://github.com/mitty93-lang/StackWeft/tree/34add6777ce325780bcc1a6fed8a45133104a693/releases/cyclemark/v0.1.0) · [Complete weights](https://github.com/mitty93-lang/StackWeft/blob/34add6777ce325780bcc1a6fed8a45133104a693/releases/cyclemark/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/34add6777ce325780bcc1a6fed8a45133104a693/releases/cyclemark/v0.1.0/verified-run/evaluation.json) · [Download ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/34add6777ce325780bcc1a6fed8a45133104a693/releases/cyclemark/StackWeft-cyclemark-v0.1.0.zip)
