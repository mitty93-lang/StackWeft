# TerrainWeft · model card

**v0.1.0 · Land-cover classification · Full weights · Offline**

**Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

## What the model does

TerrainWeft classifies the central pixel of a 3×3 historical Landsat multispectral
window as red soil, cotton crop, grey soil, damp grey soil, soil with vegetation
stubble, or very damp grey soil. The source defines a mixture class but provides
no labeled examples for it; it is not a prediction class. The model is a 48-tree
forest with depth at most 16. Plain JSON stores the complete hard voting model;
integer thresholds preserve the source tree decisions on 8-bit inputs.

## Evaluation

| Method | Official test accuracy | Macro F1 |
|---|---:|---:|
| TerrainWeft | 1,807/2,000 (90.35%) | 0.88834 |
| Nearest-centroid baseline | 1,550/2,000 (77.50%) | 0.76642 |
| Training majority class | 461/2,000 (23.05%) | 0.06244 |

The 4,435 published training windows were used for three-fold stratified
selection before the 2,000 published test windows were evaluated. The compact
32-tree depth-eight starting model reached .85722 average validation macro F1;
the selected model reached .87386. The portable export matched all 96,000
held-out individual tree predictions. At the default threshold, 57 of 2,000
test rows entered the review queue.

Damp grey soil had the lowest recall (134/211); it was most often confused with
grey soil (38 rows) and very damp grey soil (36 rows). The official train/test
splits contain no exact duplicate windows across them, but come from the same
historical subscene and their neighborhoods can overlap. The result measures
within-scene performance. Do not extrapolate it to another scene, era, or sensor.

## Access and use

Run `python terrain.py data/example.txt` from the extracted ZIP. See
[CLI and training instructions](../../releases/terrainweft/v0.1.0/README.md), [provenance](../../releases/terrainweft/v0.1.0/DATA-PROVENANCE.md),
[full weights](../../releases/terrainweft/v0.1.0/verified-run/weights.json) and [evaluation](../../releases/terrainweft/v0.1.0/verified-run/evaluation.json).
Data: Ashwin Srinivasan, UCI Statlog Landsat Satellite (CC BY 4.0),
[DOI 10.24432/C55887](https://doi.org/10.24432/C55887).
