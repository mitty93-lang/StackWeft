# ParcelCover model card

**Input:** 147 pre-extracted, multiscale spectra, texture, size and shape measurements in the pinned source header order. **Output:** an advisory class for each input row and review evidence; an aggregate tally includes only unflagged rows. Classes are asphalt, building, car, concrete, grass, pool, shadow, soil and tree, with spellings as published in the source.

## What was measured

The official 168 training rows were split by feature-vector hash within each class (130 fit, 38 development). The development score selected the **standardized all-feature nearest-class-centroid model**; more complex diagonal variants did not win selection. The final model refits all 168 training rows. Before scoring the official 507 test rows, one test row whose exact feature vector also appeared in training was excluded. There was no geographical separation or cross-city evaluation; the remaining 506 segments belong to the same documented aerial scene.

| Method | Correct / scored | Macro F1 |
| --- | ---: | ---: |
| Selected model | 371 / 506 | 0.72175624 |
| Fixed all-feature nearest centroid | 371 / 506 | 0.72175624 |
| Training majority class | 83 / 506 | 0.03131485 |

The selected model is the fixed centroid, so the two rows are expected to tie. Holdout results score every eligible raw prediction before applying review flags. Accepted-only precision is not measured here. [ArcGIS Pro's object-based classification workflow](https://pro.arcgis.com/en/pro-app/3.3/help/analysis/image-analyst/the-image-classification-wizard.htm) illustrates the industry capability; ParcelCover handles the CSV segment-classification and review step, not segmentation, imagery, or a benchmark against ArcGIS.

[Exact evaluation and confusion matrices](../../releases/parcelcover/v0.1.0/verified-run/evaluation.json) · [Complete weights](../../releases/parcelcover/v0.1.0/verified-run/weights.json) · [Data and retraining](../../releases/parcelcover/v0.1.0/PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original software and trained coefficients MIT; upstream measurements and example CC BY 4.0.
