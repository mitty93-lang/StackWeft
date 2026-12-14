# LabelRelay digit suggestion model

Given eight normalized points from a single digit trajectory in the original UCI representation, LabelRelay ranks three digits with a geometric margin. The selected complete model has eight fitted prototypes per digit. It orders a local reviewer queue; it does not publish a training label on its own. The margin is a distance separation, not a calibrated probability.

| Official held-out records | First choice | First three |
|---|---:|---:|
| Eight prototypes per digit (selected) | 3,293 / 3,498 (94.14%) | 3,459 / 3,498 |
| Four prototypes per digit | 3,187 / 3,498 | 3,447 / 3,498 |
| One centroid per digit | 2,720 / 3,498 | 3,148 / 3,498 |
| Training-majority digit | 363 / 3,498 | — |

UCI reports 14 test writers disjoint from the 30 training writers. Only the official training file was used for developing and selecting models: 5,970 fit trajectories and 1,524 hash-assigned development trajectories. The original files lack writer IDs for partitioning within training. Exact cross-file duplicate coordinates were checked; none were excluded. The selected method was refit on all 7,494 official training records. At the frozen development margin threshold 0.4, 2,909 of 2,947 high-margin holdout cases were correct (98.71%). The other 551 heldout cases go to early review. High-margin cases still require a supplied decision. This is a historic evaluation on one tablet data collection, not a guarantee for other devices, children, writers, scripts or strokes.

**Named functional reference:** [Amazon SageMaker Ground Truth automated data labeling](https://docs.aws.amazon.com/sagemaker/latest/dg/sms-automated-labeling.html) documents using model score to prioritize human annotations. This package implements offline prioritization and confirmation only, not workforce management, automatic machine labels or a hosted integration.

[Weights](../../releases/labelrelay/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/labelrelay/v0.1.0/verified-run/evaluation.json) · [Provenance](../../releases/labelrelay/v0.1.0/PROVENANCE.md) · [Guide](../../releases/labelrelay/v0.1.0/README.md)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
