# AI Industry Text Classifier · v0.1.0

**Historical synthetic baseline**  
**Project attribution:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.  
Engineering assistance: Clueweld (ChatGPT).

| Item | Details |
|---|---|
| Architecture | Multinomial naive Bayes |
| Training records | 18 |
| Held-out test | 9/9 correct |
| Comparison | 3/9 correct (majority-class baseline) |
| Runtime | Python 3.12.16 |
| Input → output | Text about AI compute, data, or applications → One of: compute, data, applications |
| Data | Original synthetic StackWeft fixtures |
| Data license | MIT |

## Artifacts

[Complete weights](https://github.com/mitty93-lang/StackWeft/blob/60a95925bd25c44ed73ec3aa7a98ff6f4f8edebe/releases/model-lab/v0.1.0/verified-run/weights.json) · [Source and data](https://github.com/mitty93-lang/StackWeft/tree/60a95925bd25c44ed73ec3aa7a98ff6f4f8edebe/releases/model-lab/v0.1.0) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/60a95925bd25c44ed73ec3aa7a98ff6f4f8edebe/releases/model-lab/v0.1.0/verified-run/evaluation.json) · [Release ZIP](https://github.com/mitty93-lang/StackWeft/blob/60a95925bd25c44ed73ec3aa7a98ff6f4f8edebe/releases/model-lab/StackWeft-model-lab-v0.1.0.zip)

- Weights SHA-256: `40d8aba6dc80cec87e944fcc6f82d6d17397479b443af30254925de5ad4bf053`

## Use

Use lab.py: load weights.json and call predict(prepare(model), words(text), model['alpha']).

Nine synthetic test examples. This score cannot be compared with the real-data Wine benchmark.
