# StackWeft Real-Data Model Benchmark v0.1.0

Train nearest-centroid and Gaussian naive Bayes classifiers from measured tabular data. Select the model on the validation split, evaluate it once on a frozen held-out split, and export usable JSON weights.

```
python benchmark.py train wine.data run-output
python -m unittest -v
```

Run `python benchmark.py predict run-output/weights.json` followed by the 13 features in UCI column order to classify a measured row. The release contains the pinned UCI Wine dataset, its attribution, reproducible training code, weights, and reported results. The dataset contains measurements from one region; the benchmark is not evidence of performance on other regions or tasks.

StackWeft is a Synthicsoft Labs LLC project. Engineering assistance: Clueweld (ChatGPT).
