# TrialStamp model card

This example reconstructs historical recorded fire area in the Montesinho study. Its fitted model is a log1p-area ridge with eight recorded weather attributes. It does not use coordinates as inputs; instead, coordinates enforce the split. 284 records fit the initial model and 85 from the X=6 strip choose regularization. Refitting uses both regions, and testing uses 134 rows from X=7–9. Exact overlapping eight-feature vectors are excluded from earlier training/development to keep their evaluations separate. The baseline predicts the fit-plus-development median.

| Historical test method | MAE, hectares | MAE, log1p(hectares) |
| --- | ---: | ---: |
| Median | 17.86112 | 1.20424 |
| Ridge | 17.90094 | 1.20094 |

These small, opposing differences do not establish a practically stronger predictor. Both evaluated models and their metrics are included to demonstrate why experiment comparisons must specify a shared metric and units. They are measured from one historic forest study with correlated regions and no external fire season validation. This is not an area warning or emergency planning tool.

[Complete ridge weights](../../releases/trialstamp/v0.1.0/verified-run/weights.json) · [Median baseline weights](../../releases/trialstamp/v0.1.0/verified-run/baseline-weights.json) · [Exact evaluation](../../releases/trialstamp/v0.1.0/verified-run/evaluation.json) · [Provenance](../../releases/trialstamp/v0.1.0/PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Code and learned coefficients MIT; attributed historical source and adapted example CC BY 4.0.
