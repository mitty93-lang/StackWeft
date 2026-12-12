# Review Sentiment Transfer · v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

A complete local English review-sentiment model. Trained on Amazon and IMDb and tested on held-out Yelp reviews. The package contains all binary presence coefficients, deterministic tokenizer and feature hashing code, labelled corpus, full training source, metrics and split hashes.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python -m unittest -q
python train.py verified-run
```

Python 3.10+, standard library only. Supply a UTF-8 JSON string as the inference input. The model evaluates English positive/negative reviews from this historical corpus. It does not provide a neutral class or reliable scores for other genres or languages.

[Dataset attribution](DATA-NOTICE.md) · [Evaluation](verified-run/evaluation.json) · [Test evidence](TEST-RESULTS.txt)
