# CanopyGate v0.1.0

Inspect a historical forest mapping model before using its predictions. Supply an evaluation JSON and the minimum class recall and sample count your review requires. The offline gate names classes that did not meet the stated targets. For inference, supply the complete weights and a vector of the 27 ASTER features expected by the original benchmark.

```sh
python canopygate.py gate verified-run/evaluation.json --min-recall .70 --min-rows 30
python canopygate.py predict verified-run/weights.json verified-run/example.json
OPENBLAS_NUM_THREADS=1 python canopygate.py train forest-type-mapping.zip rebuilt
python -m unittest -q test_canopygate
```

The .70 historical example passes all four classes. At .80, class o needs review. Pass does not certify a deployment, forecast hazards, or authorize land-management decisions. [Model card](MODEL-CARD.md) · [Data and rights](PROVENANCE.md).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
