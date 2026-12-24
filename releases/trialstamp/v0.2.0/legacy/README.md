# TrialStamp v0.1.0

TrialStamp helps an ML engineer check whether two experiment scores belong on the same chart. A receipt binds the exact model bytes to a dataset hash, held-out cohort hash, metric, unit, direction and row count. An engineer can verify a receipt against the supplied weights and compare scores without conflating different test populations or metrics.

```sh
python trialstamp.py verify verified-run/ridge-receipt.json verified-run/weights.json
python trialstamp.py compare verified-run/median-receipt.json verified-run/ridge-receipt.json
python trialstamp.py record verified-run/weights.json verified-run/ridge-measurement.json new-receipt.json
python -m unittest discover -v
```

The real historical forest-area example makes the reason concrete: ridge is slightly better in log space; the median is slightly better in hectares. Both numbers come from the same 134 held-out records, but they measure different things. The benchmark is for reproducibility, not operational prediction or alerts.

Receipt checksums detect file mismatches. They do not sign data, prove who supplied it, or verify that a claimed experiment actually ran. Keep the dataset and cohort hashes in a trusted workflow and preserve external provenance where needed. The tool never overwrites an existing receipt.

[Model card](MODEL-CARD.md) · [Complete weights](verified-run/weights.json) · [Source and replay](PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
