# GateSpool archival forest-type model

Three complete archived comparators use original ASTER spectral features and source labels. Training fits class centroids and feature scales. The gateway runs the preselected first-nine-feature standardized model; the complete ALL-feature and majority comparators use the same fitted objects. It is a historical benchmark for these recordings, not a live land classification or surveying service.

Initial fitting used 158 official training rows. Development used 40 held aside within official training, deciding first-nine (39) over all features (38). Refitted on all 198 official training signatures. The untouched official 325 held-out vectors had no exact cross-split duplicate inputs. The selected model matched 257 rows, versus 259 for all features and 136 for the training-majority comparator. The development-selected default was retained even though the all-feature model did slightly better on holdout. No contemporary location, image, tracking or collection process is exposed.

[Provenance](../../releases/gatespool/v0.1.0/PROVENANCE.md) · [Weights](../../releases/gatespool/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/gatespool/v0.1.0/verified-run/evaluation.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
