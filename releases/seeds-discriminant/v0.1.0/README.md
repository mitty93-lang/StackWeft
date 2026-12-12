# StackWeft Seeds Discriminant v0.1.0

An offline classifier for recorded wheat-kernel measurements. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest -v
```

Python 3.10+, standard-library inference. Inputs in dataset order: area, perimeter, compactness, length, width, asymmetry, groove length. Labels 1, 2 and 3 map to Kama, Rosa and Canadian. The weights include the encoder means and scales, all class coefficients, ordered features and labels. Train with `python train.py seeds_dataset.txt --out reproduced` after installing the pinned NumPy requirement. The trainer checks the exact hash before using the official source listed in [Data Notice](DATA-NOTICE.md).

Validation selected shared-covariance shrinkage using a fixed training/validation split. This benchmark measures three classes in one historical dataset. It does not classify raw images, establish grain quality, or measure generalization to other cultivars or equipment.
