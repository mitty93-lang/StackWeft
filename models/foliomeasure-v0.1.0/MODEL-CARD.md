# FolioMeasure classifier v0.1.0

A complete 12-label decision tree (maximum depth 9; minimum 8 training rows per leaf) predicts the code associated by Avila researchers with a group of four text rows. This is a historical benchmark classifier, not an authorship determination system.

**Capability reference.** [Google Cloud Document AI Custom Classifier](https://docs.cloud.google.com/document-ai/docs/custom-classifier) labels documents for downstream classification/extraction workflows. FolioMeasure implements the narrow offline analogue: accept already normalized layout features and output a class that another tool can route. It does not offer document upload, image processing, extraction, managed deployment, or general document classification.

The 10,430 official training rows were separate from 10,437 held-out rows. We found no identical feature vectors shared across the split. The complete tree predicted 7,991 of 10,437 labels (76.57%); a training-majority guess matched 4,286 (41.07%). The least-represented B class had zero matches among five test rows. The split does not establish independence by manuscript, page, or scribe. Do not generalize to unseen manuscripts or raw images. The feature values were already normalized by the source; no external input normalization pipeline is included.

[Provenance](../../releases/foliomeasure/v0.1.0/PROVENANCE.md) · [Full weights](../../releases/foliomeasure/v0.1.0/verified-run/weights.json) · [Held-out evaluation](../../releases/foliomeasure/v0.1.0/verified-run/evaluation.json). Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
