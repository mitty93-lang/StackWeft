# StrokeAtlas model card

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Version 0.1.0.

**Intended use:** Inspect archived, normalized 2D paths with geometry, class proposals and an offline visual/text report. Classes correspond to labels for individual hand movements in the source study, not words, directions given to a person, or complete signs. No participant identity, biometric recognition, camera access or production accessibility claim.

**Model:** A complete JSON template bank of transformed measured paths. The development selection compared endpoint, raw coordinates, centered/scaled shape, and shape plus scaled motion differences. The chosen representation uses shape and differences and takes the average distance to the two closest training examples in each class. The gate compares normalized distance and rank margin and reports uncertainty by leaving a record unclassified; no score is a calibrated probability.

**Data and holdout:** 360 recorded curves, 30 exact duplicates excluded, no label conflicts. 190 fit, 60 development, 80 archival holdout, with no duplicate fingerprints crossing the split. Model and gate chosen on development only. Selected top-1/top-3: 65/73 of 80, raw-coordinates 61/78, endpoint 26/52; majority 6 correct first. The gated cohort has 55 retained and 51 first labels matching the archived class, with 25 abstentions. Source notes record four people and two sessions but do not attach these identifiers to rows. This establishes neither unseen-performer validity nor full sign-language comprehension.

**Replay:** Get the [exact source](../../releases/strokeatlas/v0.1.0/PROVENANCE.md) and run `python strokeatlas.py train upstream.zip replay`. Compare all five [verified outputs](../../releases/strokeatlas/v0.1.0/verified-run/), including [weights](../../releases/strokeatlas/v0.1.0/verified-run/weights.json), [evaluation](../../releases/strokeatlas/v0.1.0/verified-run/evaluation.json) and the HTML report.
