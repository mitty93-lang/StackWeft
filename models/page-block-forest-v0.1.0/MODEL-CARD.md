# Page Block Forest v0.1.0

**Five block classes · Nine trees · Complete CPU model**

Project attribution: **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

| Split / model | Records | Correct | Macro-F1 |
|---|---:|---:|---:|
| Train / compact forest | 3,231 | 3,028 | 0.7579 |
| Validation / compact forest | 1,119 | 1,043 | 0.7945 |
| Held out / compact forest | 1,030 | 956 | 0.7765 |
| Held out / single tree | 1,030 | 994 | 0.7701 |

The forest improved macro-F1 by 0.00638 and made 38 more overall errors. Macro-F1 weights classes equally; overall accuracy is dominated by text blocks. Only ten graphics appeared in the holdout. This release records the tradeoff rather than replacing the baseline. 16-bit unsigned leaf scores preserve all 1,119 validation decisions and use 3,600 versus 14,400 raw bytes. That count excludes tree structure and JSON. The model includes all trees and requires already measured features.

[Source data: Page Blocks Classification, Donato Malerba](https://doi.org/10.24432/C5J590) · CC BY 4.0. Code and model weights MIT. This is a vector-level split; source document identifiers were absent. [Data notice](https://github.com/mitty93-lang/StackWeft/blob/4cb03ef7e2c9f748dbe42d544f750ee0149e8d84/releases/page-block-forest/v0.1.0/DATA-NOTICE.md) · [Evaluation and checksums](https://github.com/mitty93-lang/StackWeft/blob/4cb03ef7e2c9f748dbe42d544f750ee0149e8d84/releases/page-block-forest/v0.1.0/verified-run/evaluation.json).

Inference: `python inference.py verified-run/weights.json verified-run/example.json`. Training: CPython 3.12.16, NumPy 2.3.5, scikit-learn 1.8.0, GNU gzip 1.13, Linux x86-64 CPU.

[Source](https://github.com/mitty93-lang/StackWeft/tree/4cb03ef7e2c9f748dbe42d544f750ee0149e8d84/releases/page-block-forest/v0.1.0) · [Full weights](https://github.com/mitty93-lang/StackWeft/blob/4cb03ef7e2c9f748dbe42d544f750ee0149e8d84/releases/page-block-forest/v0.1.0/verified-run/weights.json) · [ZIP](https://github.com/mitty93-lang/StackWeft/blob/4cb03ef7e2c9f748dbe42d544f750ee0149e8d84/releases/page-block-forest/StackWeft-page-block-forest-v0.1.0.zip)

Weights SHA-256: `5606e2e6124f515c0fe2450fe52da22adedd21eb0ca7454ac3d4b3d154336a38`  
ZIP SHA-256: `92e554368b2aa328acf0049ef663047973c41b0996d87771c58eaf20293ae820`
