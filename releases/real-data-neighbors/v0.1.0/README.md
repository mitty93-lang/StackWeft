# StackWeft Real-Data Nearest Neighbors v0.1.0

Train a standardized nearest-neighbor classifier from the same UCI Wine measurements used in StackWeft’s first real-data run. It verifies the previous evaluation receipt’s data and split hashes, chooses k from 1, 3, 5 and 7 using validation data, and evaluates the chosen model on the same held-out rows without using them for training or model selection.

```
python neighbors.py train wine.data baseline-evaluation.json run-output
python -m unittest -v
```

The CLI also accepts `predict`, a weights file, and 13 measured features in UCI column order. The downloadable package includes JSON weights, the prior and new evaluation receipts and the source measurements with CC BY 4.0 attribution. The nearest-neighbor weights store standardized training examples, not just aggregate parameters. The comparison is specific to this frozen, well-known benchmark.

StackWeft is a Synthicsoft Labs LLC project. Engineering assistance: Clueweld (ChatGPT).
