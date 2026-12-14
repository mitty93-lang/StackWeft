# SilhouetteDesk model card

The classifier reviews 18 integer silhouette features, such as compactness and rectangularity, extracted by an upstream process. It learns interquartile feature scaling and selects nearest-neighbor count from a separate development subset. The serialized model contains the 658 reference feature rows and scaling, and does not need the original inputs at inference time. Near-competing-shape and out-of-range cues support review; distance margins are not calibrated probabilities.

The pinned source archive has nine 94-row files (846 rows). The first five train the feature geometry, the next two choose the number of neighbors, and the last two (188 rows) are held out. Exact duplicate feature vectors would be excluded from later partitions; none occurred. All views can still depict one of the same four physical objects. This is an archive-file split, not an unseen-object, camera, or facility test.

See the frozen evaluation file for per-class counts, exact source split, holdout scores against a scaled centroid and training majority, and reviewer flag counts. Two car models account for much of the classification ambiguity; the model is not an industrial acceptance gate or a public-road tool.

[Complete weights](../../releases/silhouettedesk/v0.1.0/verified-run/weights.json) · [Exact evaluation](../../releases/silhouettedesk/v0.1.0/verified-run/evaluation.json) · [Provenance](../../releases/silhouettedesk/v0.1.0/PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Code MIT; reference measurements and adapted examples retain CC BY 4.0.
