# IntegerLoom Wine cultivar model v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. This complete model predicts one of three UCI class codes from 13 chemical measurements. The classes are local historical classes, not judgments of wine quality, provenance or authenticity. Use it to exercise offline fixed-point CPU inference and compare export with exact reference math.

On 43 frozen records, the fixed-point model classified 41 correctly, versus 31 for unscaled Euclidean centroids and 17 for the majority class. The integer output and exact rational standardized centroid rule agreed on all 43 records. Training used 135 rows. The holdout uses stratified feature hashes, not independent vintages or geographic regions. The model is not validated beyond this dataset.

A portable model contains the complete integer coefficient matrix and offsets. The fit uses training-only centroids and per-feature global population variances, equivalent to inverse-variance weighted squared distance before integer rounding. No learned numbers are hidden behind an external endpoint. See [reproduction and license](PROVENANCE.md).
