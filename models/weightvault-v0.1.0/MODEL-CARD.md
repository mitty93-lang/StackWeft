# WeightVault historical reactions reference

The model is a complete robust median reference. It trains a pooled historical median plus three group-conditioned comparators. The selected default uses the pooled fit because its development error was lowest. Published weights include all supported learned medians and the exact feature/weight ordering. The Python CLI verifies the non-executable F64 tensor format and exact portable JSON consistency, then predicts from an explicit local input.

| Later holdout, 3,976 records | MAE in reactions |
|---|---:|
| Selected pooled median | 149.918763 |
| Post type with pooled backoff | 152.647636 |
| Post type + coarse hour | 152.968561 |
| Post type + weekend | 155.741952 |

Split uses whole observation dates: 2,218 initial training examples, 802 development beginning 2016-12-21, 3,976 heldout from 2017-09-16. The model refit on 3,020 non-holdout rows. Exact duplicates of retained experimental fields were removed. Date ordering is not account-disjoint; population and platform differ today. Counters are historical public observations as distributed, not guaranteed equal exposure windows. Results do not justify campaign forecasting or targeting.

[Provenance](../../releases/weightvault/v0.1.0/PROVENANCE.md) · [Weights](../../releases/weightvault/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/weightvault/v0.1.0/verified-run/evaluation.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
