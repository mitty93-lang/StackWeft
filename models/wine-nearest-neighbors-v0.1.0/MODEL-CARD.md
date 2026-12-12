# Wine Nearest Neighbors · v0.1.0

**Experiment · not promoted**  
**Project attribution:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.  
Engineering assistance: Clueweld (ChatGPT).

| Item | Details |
|---|---|
| Architecture | Standardized Euclidean nearest neighbors, k=1 |
| Training records | 110 |
| Validation | 34/34 correct |
| Held-out test | 30/34 correct |
| Comparison | 33/34 correct (Gaussian NB baseline) |
| Runtime | Python 3.12.16 |
| Input → output | 13 finite chemical measurements in UCI feature order → Cultivar class 1, 2, or 3 |
| Data | UCI Wine, measured chemical features ([source](https://doi.org/10.24432/C5PC7J)) |
| Data license | CC BY 4.0 |

## Artifacts

[Complete weights](https://github.com/mitty93-lang/StackWeft/blob/1848979155100c9a9507effde49acbd27909b023/releases/real-data-neighbors/v0.1.0/verified-run/weights.json) · [Source and data](https://github.com/mitty93-lang/StackWeft/tree/1848979155100c9a9507effde49acbd27909b023/releases/real-data-neighbors/v0.1.0) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/1848979155100c9a9507effde49acbd27909b023/releases/real-data-neighbors/v0.1.0/verified-run/evaluation.json) · [Release ZIP](https://github.com/mitty93-lang/StackWeft/blob/1848979155100c9a9507effde49acbd27909b023/releases/real-data-neighbors/StackWeft-real-data-neighbors-v0.1.0.zip)

- Weights SHA-256: `5e1371918a236388872fae84edc04d49f4c2cc9a4cf37b2c418b0d50dfeb06b6`
- Held-out split SHA-256: `209d83cf0b61629925c0b6877da52a576240b3ea6095bf44f950f74abd87d41f`

## Use

Run neighbors.py predict with weights.json and the 13 features.

The selected k = 1 model made three more held-out errors than the recommended baseline. Its complete artifact stores standardized public training vectors.
