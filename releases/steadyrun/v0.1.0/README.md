# SteadyRun v0.1.0

Run and compare small numeric classification models on a plain CPU without installing a model runtime. SteadyRun is for developers and reviewers moving a lightweight scoring model between applications. It checks the exact named inputs, rejects requests above a declared arithmetic limit, and produces a receipt you can replay against the original bytes.

## First run

Use Python 3.10+ from the unpacked ZIP:

```sh
python steadyrun.py run verified-run/example.json --max-terms 1000 > receipt.json
python steadyrun.py check verified-run/example.json receipt.json
python steadyrun.py compare verified-run/example.json verified-run/ridge-comparator.json --max-terms 1000
python -m unittest -v
```

Use JSON rows with a unique `id` and a `features` object. The model declares the field order and class IDs, one finite affine weight vector per class, and one bias per class. Inspect `verified-run/weights.json` for the format. Order of JSON feature keys doesn't matter; omissions, extras and duplicates are rejected. The budget counts dot-product feature terms per model, not time, memory, bias calculations or sorting. Scores and margins are not calibrated probabilities. SHA-256 receipts identify exact replay, not the operator or authorship of the data.

The included weights use real 1985 automobile specification records as a non-operational worked example. On 62 records from seven disjoint held-out manufacturers, the development-selected centroid predicted 21 recorded body styles and the historical comparator predicted 45. The engine exposes both for comparison; this small historical benchmark does not establish performance on current vehicles.

[Model card](MODEL-CARD.md) · [Data and exact replay](PROVENANCE.md) · [Licensing](NOTICE)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
