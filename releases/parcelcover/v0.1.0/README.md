# ParcelCover v0.1.0

ParcelCover turns an existing table of urban aerial image-segment measurements into a draft nine-class inventory for a GIS analyst. It flags repeated feature rows, questionable model scores and features far outside the available training examples. The JSON report separates flagged segments from the screening counts. Those counts describe input segments, not square metres, property parcels or official land-use decisions.

```sh
python parcelcover.py audit verified-run/example.csv
python -m unittest discover -v
``

Extract the release and use Python 3.10 or later. Start with nine genuine segments, one per class, from the held-out source. Keep all 147 named columns in the original Urban Land Cover order; the optional leftmost `class` column is echoed but never used for inference. If the analyst wants a stricter review queue, try `--margin 0.12` and compare the resulting counts. A score gap is not confidence: it is the difference between the best two prototype scores. Flags are screening heuristics, not calibrated uncertainty; review imagery and geometry independently. This tool does not segment raster images, read cadastral geometry or compute area percentages.

[Model card](MODEL-CARD.md) · [Data and retraining](PROVENANCE.md) · [Citation](CITATION.cff)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Catalog SW-26-03 GIS and planning assistance.
