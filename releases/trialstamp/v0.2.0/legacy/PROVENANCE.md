# TrialStamp provenance and replay

Paulo Cortez and Aníbal de Jesus Raimundo Morais (2007), [Forest Fires](https://doi.org/10.24432/C5D88D), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The source contains 517 measured records; the included example reformats eight recorded predictors from one held-out row. No full dataset is redistributed.

```sh
curl -fL 'https://archive.ics.uci.edu/static/public/162/forest+fires.zip' -o upstream.zip
python benchmark.py train upstream.zip replay
diff -r verified-run replay
```

Source ZIP SHA-256: `abd40d6142b5e30fea73ff7292f91dcdd8b64bf3b3f36e20f96c37f5d14f06fb`. The trainer produces actual ridge and baseline weights, measured outcomes, exact holdout and weights hashes, and verification-ready receipts. The two recorded score fields are not interchangeable.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
