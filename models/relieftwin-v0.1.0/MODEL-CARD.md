# ReliefTwin model card

**Model:** inverse-distance interpolation over 7,880 learned elevation cell means with at least eight physical source observations per cell. Angular cells are 0.01° wide. The exported model stores only the cell index, learned mean altitude and observation count, not the original road graph, road IDs, or per-point measured altitudes. Fixed neighbor limits and power are chosen only on development tiles. Geographic distances use a local latitude-adjusted approximation.

**Task:** estimate sampled elevation for exploratory offline twin profiles of the historic North Jutland road region. Model requires at least three learned cells within 3 km and the bounding box of the training coordinates. It returns a review result with no estimate otherwise. Not an elevation survey, routing engine, live sensor model, or flood/road-safety decision system.

## Frozen spatial test

Assign whole 0.05° tiles by a fixed salted hash: 403 train, 127 development and 143 held out. Train plus development refit uses 347,231 rows. Evaluate every eleventh original source row inside test tiles to keep the walk-through reproducible. The resulting holdout has 7,990 distinct record indices; 7,450 (93.24%) have enough training support. The 540 unsupported observations are excluded from every method's error summary. Tile partitions do not prove that roads or surrounding terrain are physically unrelated. Marginally adjacent tiles can still share local structure.

| Method, same supported holdout | MAE m | RMSE m |
| --- | ---: | ---: |
| ReliefTwin | 6.5997619 | 10.1944998 |
| Nearest trained cell | 7.0523606 | 11.0032296 |
| Training global mean | 14.3780025 | 17.6829520 |

Model errors are much larger than the survey's source precision. No grade error or geographic transfer was validated. Fitted cell distances, counts and no-support cases remain visible in output.

[Reproducible method](../../releases/relieftwin/v0.1.0/PROVENANCE.md) · [Complete fitted surface](../../releases/relieftwin/v0.1.0/verified-run/weights.json) · [Exact metrics](../../releases/relieftwin/v0.1.0/verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Code and original model MIT with upstream dataset and OpenStreetMap attribution preserved.
