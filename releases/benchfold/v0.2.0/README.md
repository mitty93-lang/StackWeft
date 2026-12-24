# BenchFold Evaluation Workbench v0.2.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

BenchFold is a reproducible local model evaluation application for instructors and researchers. It trains three frozen nearest-centroid variants from a real historical penguin morphology dataset, selects features on the development split, reproduces all four original artifacts, then exports predictions for every held-out record, per-class metrics, confusion matrices, paired comparisons and a standalone HTML report. The complete fitted weights are included. No account, model API or extra dependency is required.

## Quick start

Extract the ZIP, use Python 3.10+ and run:

```sh
python -B evaluation_workbench.py evaluate data/penguins.csv evaluation.zip
python -B evaluation_workbench.py verify data/penguins.csv evaluation.zip --sha256 BUNDLE_DIGEST
python -B benchfold.py predict verified-run/weights.json verified-run/example.json
python -B -m unittest discover -v
```

Replace BUNDLE_DIGEST with the SHA-256 printed by the first command. Open report.html from the evaluation ZIP. It contains model comparison and confusion tables, with full row-level predictions in heldout.csv, report.json, receipt.json and the exactly reproduced original weights, evaluation and examples. The verify command regenerates the whole bundle and compares exact bytes using the external pin. The source and reference files remain unchanged; output ZIP must be new.

## Measured evaluation

109 observations from 2007 fit the initial variants; 114 from 2008 select features. The selected model is refit on the 223 earlier observations; 119 records from 2009 remain held out of fitting. Of these 119, the selected full morphology classifier correctly labels 115, bill-only 107, size-only 88 and the training majority baseline 52. The workbench reports exact row-level agreement/disagreement counts and class precision/recall; undefined precision is null. The public frozen source contains 344 rows including two excluded for missing measurements. The original native model only accepts four positive finite morphology measurements; island, sex and year are not input features. This edition provides historical benchmark evaluation, not wildlife identification or individual identity separation. It retains the original fitted parameters rather than claiming a new model.

## Files and workflow

- data/penguins.csv: unchanged Palmer Penguins source, verified hash.
- verified-run/: four exact original trained/test outputs.
- benchfold.py: original training and prediction.
- evaluation_workbench.py: source-pinned train replay, complete holdout ledger, report, deterministic archive and verification.
- MODEL-CARD.md, PROVENANCE.md: original model scope, data provenance, and metrics.
- example-report.json: complete new report from the archive.
- package_release.py: manifest-based deterministic source package.

The report includes observed labels only from the holdout data, not imputed labels. The report is local and retrospective; it uses no external service. Invalid or altered source, references, bundle or destination are rejected. To train independently on the original source run python -B benchfold.py train data/penguins.csv replay into a fresh directory. The integrated workbench insists on the exact frozen dataset and reference artifacts.

## Attribution and terms

Palmer Penguins data: Allison Horst, Alison Hill and Kristen Gorman, 2020, CC0; original preserved at https://github.com/allisonhorst/palmerpenguins/blob/main/inst/extdata/penguins.csv. Original code/model MIT grant retained. Exact Synthicsoft first-party attribution license included; data remains CC0. See LICENSE, LICENSE-LEGACY-MIT, LICENSE-SYNTHICSOFT-ATTRIBUTION and NOTICE.
