# Review Sentiment Transfer · v0.1.0

**STACKWEFT MODEL LIBRARY** · Text sentiment · Cross-domain holdout · Complete int8 weights

**Project attribution:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

[Weights](https://github.com/mitty93-lang/StackWeft/blob/66ae3872c02e934d19e19bff62bb112e76e0ede5/releases/review-sentiment-transfer/v0.1.0/verified-run/weights.json) · [ZIP](https://github.com/mitty93-lang/StackWeft/blob/66ae3872c02e934d19e19bff62bb112e76e0ede5/releases/review-sentiment-transfer/StackWeft-review-sentiment-transfer-v0.1.0.zip) · [Source](https://github.com/mitty93-lang/StackWeft/tree/66ae3872c02e934d19e19bff62bb112e76e0ede5/releases/review-sentiment-transfer/v0.1.0) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/66ae3872c02e934d19e19bff62bb112e76e0ede5/releases/review-sentiment-transfer/v0.1.0/verified-run/evaluation.json) · [Dataset notice](https://github.com/mitty93-lang/StackWeft/blob/66ae3872c02e934d19e19bff62bb112e76e0ede5/releases/review-sentiment-transfer/v0.1.0/DATA-NOTICE.md)

## Task and measured results

Classify English review sentences as positive or negative. The held-out reviews are from Yelp, a source excluded from training and hyperparameter selection. The model uses normalized word presence, a CRC32 bucket tokenizer and Bernoulli log odds. The selected configuration has 4,096 buckets, no bigrams and alpha 1.0.

| Split | Sources | Reviews | Correct | Macro F1 | 512-bucket baseline correct |
|---|---|---:|---:|---:|---:|
| Train | amazon, imdb | 1570 | 1471 | 0.9369 | 1270 |
| Validation | amazon, imdb | 406 | 323 | 0.7954 | 295 |
| Test | yelp | 994 | 733 | 0.7361 | 676 |

The held-out majority baseline was 499/994. The packed model preserved all 406 validation predictions at 4,096 coefficient bytes versus 32,768 float64 bytes before encoding. This does not quantify performance on newer reviews, other languages or neutral sentiment.

## Data and reproduction

[UCI Sentiment Labelled Sentences](https://doi.org/10.24432/C57604) by Dimitrios Kotzias and colleagues, CC BY 4.0. The package includes 2,970 normalized unique rows, excluding duplicate and label-conflicted text. Training and validation are disjoint; no exact normalized text crosses splits. Code and weights use MIT. Python 3.10+; no external packages.

```sh
python inference.py verified-run/weights.json verified-run/example.json
python train.py verified-run
```

Weights SHA-256: `62c11cf88daf4ee7af027d861526a7d3e67d79805318b733e30e9fdd0b755a53`  
ZIP SHA-256: `8314c9bf36f4c8018be03d65701c57e32bd6fd9d44154d1f79566c29079b8357`
