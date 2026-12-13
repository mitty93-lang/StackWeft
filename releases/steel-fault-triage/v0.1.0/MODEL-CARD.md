# Steel Fault Triage · v0.1.0

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

## About

Ranks seven types of steel-surface fault from 27 precomputed measurement fields. It is a benchmark and triage research tool for quality-control teams, not an image detector or an automated production decision-maker. The complete model format and training pipeline let reviewers audit the decision and compare their own alternatives.

## Quick start

```sh
python inference.py verified-run/weights.json verified-run/example.json
```

The command reports a candidate label, a vote margin and whether the margin passes the review threshold. Use Python 3.11+; inference has no training dependency.

## Evaluation

| Method | Correct out of 365 | Macro F1 |
|---|---:|---:|
| Packed forest | 276 | 0.7909 |
| Single-tree baseline | 253 | 0.5629 |

At the fixed 0.10 margin, 250 of 308 ranked predictions were correct and 57 were marked for review. The integer-leaf export preserved all 365 holdout class predictions. The split groups identical vectors, but the source does not identify lots or machines: there is no plant-level or lot-level holdout. The holdout includes seven Dirtiness examples, so that class score should not be treated as stable.

Data: [UCI Steel Plates Faults](https://doi.org/10.24432/C5J88N), CC BY 4.0. Original source and weights: MIT.
