# CanopyGate forest map classifier v0.1.0

Complete shrinkage linear discriminant classifier on 27 published ASTER feature measurements. The four labels are the source's d, h, s, o codes. Use this for historical model evaluation and demonstrations of per-category acceptance gates, not evidence of current land cover.

**Capability reference:** [Google Earth Engine supervised classification](https://developers.google.com/earth-engine/guides/classification) documents training a labeled classifier and reviewing a confusion matrix. CanopyGate implements the narrow feature-input and per-class evidence gate locally. It does not download imagery, derive geospatial features, process raster tiles, or deploy managed models.

The official test split had 277 correct of 325 versus 136 for a training-majority guess. No test feature vector exactly duplicated a training vector. The weakest class o had 34 correct of 46 (73.91%). Official train/test rows do not demonstrate geography disjointness or performance on a different region, sensor, or time window.

[Provenance](../../releases/canopygate/v0.1.0/PROVENANCE.md) · [Weights](../../releases/canopygate/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/canopygate/v0.1.0/verified-run/evaluation.json). Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
