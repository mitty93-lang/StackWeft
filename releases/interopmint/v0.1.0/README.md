# InteropMint v0.1.0

InteropMint gives an ML engineer a complete worked model handoff: a trained native ONNX graph, readable full weights, an SPDX 2.3 file inventory, exact data attribution, and a verifier that rebuilds and compares every published byte before running a prediction. It demonstrates the open model interchange and standards capability in SW-29-06, anchored to [ONNX](https://onnx.ai/) and [SPDX](https://spdx.github.io/spdx-spec/v2.3/).

## Use it

Python 3.12 and pinned dependencies:

    python -m pip install --only-binary=:all: -r requirements.txt
    python interopmint.py verify data/seeds_dataset.txt verified-run
    python interopmint.py predict data/seeds_dataset.txt verified-run verified-run/example.json
    python interopmint.py build data/seeds_dataset.txt regenerated
    python -m unittest discover -v

The example returns Kama, Rosa, and Canadian and the exact native graph hash. A changed graph, source, declaration, or fixture is rejected before inference. To qualify your own measurements against this shipped kit, supply a JSON object with a `cases` array of numeric rows in the seven-feature order on the model card. The three outputs are class labels, not calibrated probabilities.

The qualified workflow regenerates this included open model and dataset only; it does not load or execute arbitrary submitted ONNX graphs or external tensor resources. Model accuracy is measured on the one archived three-class study, not on new farms or other classes.

[Model card](MODEL-CARD.md) · [Data provenance](PROVENANCE.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
