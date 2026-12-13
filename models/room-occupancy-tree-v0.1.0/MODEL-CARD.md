# Room Occupancy Tree v0.1.0

**Chronological benchmark · Five-node tree · Complete CPU model**

Project attribution: **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

| Split / method | Records | Correct | Occupied detected | Occupied missed | F1 |
|---|---:|---:|---:|---:|---:|
| Train / tree | 1,374 | 1,372 | 821 | 2 | 0.9988 |
| Validation / tree | 2,882 | 2,881 | 776 | 0 | 0.9994 |
| Held out / tree | 698 | 517 | 110 | 181 | 0.5486 |
| Held out / single-light baseline | 698 | 517 | 110 | 181 | 0.5486 |

Both methods tied on the January holdout. Neither reliably detected occupancy on those days; the baseline remains the simpler reference. The threshold conversion preserved all 2,882 validation decisions and halved raw threshold bytes from 16 to 8. This count does not include JSON, topology or class labels. The complete model includes field order, both thresholds and the full tree. No microphones, images, motion signals or personal identifiers enter inference.

[Room Occupancy Estimation, Singh and Chaudhari](https://doi.org/10.24432/C5P605) · CC BY 4.0. Code and model: MIT. Evaluation covers a single experimental room, with repeat feature vectors removed; it is not a production reliability estimate. [Data notice](https://github.com/mitty93-lang/StackWeft/blob/ffa74ad7938ec7d17e97a041d739f637cb331f2b/releases/room-occupancy-tree/v0.1.0/DATA-NOTICE.md) · [Metrics](https://github.com/mitty93-lang/StackWeft/blob/ffa74ad7938ec7d17e97a041d739f637cb331f2b/releases/room-occupancy-tree/v0.1.0/verified-run/evaluation.json).

Inference: `python inference.py verified-run/weights.json verified-run/example.json`. Training used Python 3.12.16, NumPy 2.3.5 and scikit-learn 1.8.0 on Linux x86-64.

[Source](https://github.com/mitty93-lang/StackWeft/tree/ffa74ad7938ec7d17e97a041d739f637cb331f2b/releases/room-occupancy-tree/v0.1.0) · [Complete weights](https://github.com/mitty93-lang/StackWeft/blob/ffa74ad7938ec7d17e97a041d739f637cb331f2b/releases/room-occupancy-tree/v0.1.0/verified-run/weights.json) · [ZIP](https://github.com/mitty93-lang/StackWeft/blob/ffa74ad7938ec7d17e97a041d739f637cb331f2b/releases/room-occupancy-tree/StackWeft-room-occupancy-tree-v0.1.0.zip)

Weights SHA-256: `aabd3c237efd3732b8e6f4390e6b5bb0c28fa04e6717fac4b59e4ce67dea4106`  
ZIP SHA-256: `3f0e68937017365cb679667bab798bcbab9531a8b233295881707e8501fdf2cd`
