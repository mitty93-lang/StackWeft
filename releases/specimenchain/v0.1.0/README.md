# SpecimenChain v0.1.0

See exactly which file produced a model before you reuse it. SpecimenChain is for research teams who need an auditable local handoff: it records the original data, derived measurement snapshot, fitted weights, and evaluation with matching fingerprints. It can rerun the preparation, training, and inference and reject a changed artifact.

## First run

Use Python 3.10+ from the ZIP:

```sh
python specimenchain.py verify data/upstream.csv verified-run
python specimenchain.py retrieve verified-run/example.json
python specimenchain.py train data/upstream.csv rebuilt
python -m unittest -v
```

The demonstration uses genuine legacy flower measurements and does not need the network or Python dependencies. Supply JSON arrays with four numeric features in the documented order to retrieve archive group candidates. The tool compares numeric specimens only; it does not identify a living plant from an image, advise cultivation, or establish safety. The included recipe is for the exact source format. Use the lineage pattern as a starting point for other lawful research sources, not as an automatic license or authenticity verifier.

The fitted model found the recorded group first in 26 of 30 held-out specimens, versus 22 for an all-feature centroid and 19 using the two sepal features alone. Data come from one historical benchmark; this isn't evidence on a new collection.

[Model card](MODEL-CARD.md) · [Attribution and exact source](PROVENANCE.md) · [Lineage manifest](verified-run/lineage.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
