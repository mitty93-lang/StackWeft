# PatchQuant v0.1.0

PatchQuant shows a developer what changes when a small outdoor-texture classifier is converted to integer prototype weights. Export one of three signed precisions, run the exported model without loading its floating weights, or audit side-by-side label disagreements before selecting a format. Input is a JSON object with 16 existing patch measurements, not a photo. Inference, compiling and audit run on Python 3.10+ standard library; no service or dependencies.

```sh
python patchquant.py predict verified-run/example.json
python patchquant.py compile --bits 6 > patchquant-6.json
python patchquant.py run-int patchquant-6.json verified-run/example.json
python -m unittest discover -v
```

Pass `audit` a JSON array of up to 10,000 records `{"features": {...}, "label":"GRASS"}`. The reference label is optional and only echoed for review. The bundled example is an actual UCI test patch. The schema and field order are available in [the full compiled model](verified-run/int8.json). The two centroid coordinates and fixed region pixel count are not model features.

On the fixed historical holdout, signed 8-bit predictions agreed with float on 1,843/1,851 patches. The float preprocessing runs before integer scoring; Python is the reference, not a target-device speed or packed-file implementation. [Model card](MODEL-CARD.md) · [Data and reproducible train](PROVENANCE.md) · [Exact results](verified-run/evaluation.json) · [Complete float weights](verified-run/weights.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Source and fitted model MIT; source measurements and real excerpt retain CC BY 4.0.
