# Source and exact training

Deterding, D., Niranjan, M., and Robinson, T. (1988). *Connectionist Bench (Vowel Recognition - Deterding Data)* [Dataset]. UCI Machine Learning Repository, [DOI 10.24432/C58P4S](https://doi.org/10.24432/C58P4S), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Use the archive's publisher-prepared `vowel-context.data`; it reformats the original measurement table as documented by Peter Turney. We ignore the sex column and omit group identifiers from both the weights and example vectors. The example copies four unchanged measured input vectors from the official holdout into JSON. Full source data is not bundled; original code and fitted weights are MIT, measured fixture vectors retain upstream credit and CC BY 4.0.

```sh
curl -fL 'https://archive.ics.uci.edu/static/public/152/connectionist%2Bbench%2Bvowel%2Brecognition%2Bdeterding%2Bdata.zip' -o source.zip
python vowelfacet.py train source.zip replay
diff -r verified-run replay
```

Source SHA-256: `65af0381f52f1805cd0e0c18e84652a95da6bd6e0288337e6642e4b6d5f51018`. Fit rejects a source digest or official split mismatch. Scale uses only training observations; tuning uses leave-one-training-speaker-out, followed by full original training and held-out evaluation. Three recipes share the same held-out protocol; only the development-selected recipe and the fixed single-centroid baseline are evaluated there.
