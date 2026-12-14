# RecipeBench model card

**Purpose:** auditable recipe selection and an example historical binary model for wholesale channel. The full export contains per-class means, variances and priors for six spend fields. A proper group column determines development and test boundaries but is excluded from inference. Candidate transforms are log totals, log shares, or raw scaled totals; each combines with one of three variance floors. The first N fixed recipes are tested under that budget. Ties keep the earlier recipe.

Training/refit: 363 cases from two regions; validation uses leave-one-region-out across those two groups only. The selected recipe had 327/363 group-held-out development predictions correct. An untouched third region has 77 cases. Top-1 classification: 68/77 selected, 67/77 raw model, 59/77 training majority. Region and target never enter features. No actual customer identifiers are bundled, and duplicate vectors are rejected before training.

The outcome is specific to this one recorded distributor. The trained example is a research demonstration, not advice for pricing, treatment of individual customers, financial decisions, or transfer to other stores. A one-case gain does not support comparative superiority. Shrinkage guards small fitted variances; it does not guarantee calibration.

[Trained weights](../../releases/recipebench/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/recipebench/v0.1.0/verified-run/evaluation.json) · [Data license](../../releases/recipebench/v0.1.0/PROVENANCE.md)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
