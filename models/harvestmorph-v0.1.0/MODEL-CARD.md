# HarvestMorph model card

**Input:** area, perimeter, major and minor axes, eccentricity, convex area and extent from a preprocessed rice-grain image. **Output:** a suggested Cammeo or Osmancik label, geometry and model-range review cues, and sample counts/shares for records that did not trigger a cue. A small score difference is a screening signal, not a confidence estimate. Shares are proportions of suggestions on accepted sample records, not true proportions in a commercial lot.

## Scientific comparison

The 3,810 physical grains were represented by distinct measured feature vectors. Use a stable class-stratified feature hash to assign 2,286 fit, 762 development and 762 final held-out vectors. The initial split groups exact repeated vectors and quarantines conflicting labels. There were no repeated or invalid vectors in this source revision. Fit a covariance regularization setting using development data; refit the selected recipe on the 3,048 fit/development vectors. Two simple comparators use the same released split.

| Method | Correct / 762 | Balanced accuracy |
| --- | ---: | ---: |
| Selected seven-feature regularized model | 701 | 0.92191985 |
| Seven-feature standardized centroid | 694 | 0.91079670 |
| Major-axis-only centroid | 705 | 0.92728091 |

The simple major-axis model performed slightly better on held-out data. It is included as a selectable comparator. Default choice follows the development selection and is not revised after observing the test. No independent farm, production line, harvest source, lighting, or camera holdout was available, and no lot-level inference claim is made. Holdout metrics score all eligible grains before applying the screening cues. The model does not ingest images, confirm food quality, or assess varieties beyond these two.

[Exact measurements, regulation setting and confusion matrices](../../releases/harvestmorph/v0.1.0/verified-run/evaluation.json) · [Complete default and comparator weights](../../releases/harvestmorph/v0.1.0/verified-run/weights.json) · [Training recipe](../../releases/harvestmorph/v0.1.0/PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code and fitted weights MIT; measured data and excerpts retain upstream CC BY 4.0 attribution.
