# Wine Gaussian Naive Bayes · v0.1.0

**Selected real-data baseline**  
**Project attribution:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.  
Engineering assistance: Clueweld (ChatGPT).

| Item | Details |
|---|---|
| Architecture | Gaussian naive Bayes |
| Training records | 110 |
| Validation | 34/34 correct |
| Held-out test | 33/34 correct |
| Comparison | 14/34 correct (majority-class baseline) |
| Runtime | Python 3.12.16 |
| Input → output | 13 finite chemical measurements in UCI feature order → Cultivar class 1, 2, or 3 |
| Data | UCI Wine, measured chemical features ([source](https://doi.org/10.24432/C5PC7J)) |
| Data license | CC BY 4.0 |

## Artifacts

[Complete weights](https://github.com/mitty93-lang/StackWeft/blob/c6af7b339143bc99b029b4e6c5ada8af76e03094/releases/real-data-benchmark/v0.1.0/verified-run/weights.json) · [Source and data](https://github.com/mitty93-lang/StackWeft/tree/c6af7b339143bc99b029b4e6c5ada8af76e03094/releases/real-data-benchmark/v0.1.0) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/c6af7b339143bc99b029b4e6c5ada8af76e03094/releases/real-data-benchmark/v0.1.0/verified-run/evaluation.json) · [Release ZIP](https://github.com/mitty93-lang/StackWeft/blob/c6af7b339143bc99b029b4e6c5ada8af76e03094/releases/real-data-benchmark/StackWeft-real-data-benchmark-v0.1.0.zip)

- Weights SHA-256: `eed18f5244eea52bf589e66367d3a74b1e766579d405b8fd156e5f0258876a8f`
- Held-out split SHA-256: `209d83cf0b61629925c0b6877da52a576240b3ea6095bf44f950f74abd87d41f`

## Use

Run benchmark.py predict with weights.json and the 13 features. The CLI uses the selected Gaussian variant.

Small single-region dataset. Held-out accuracy applies to this fixed UCI split.
