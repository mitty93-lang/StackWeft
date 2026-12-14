# BenchFold

Three standardized nearest-centroid models use four morphology measurements, bill dimensions alone, or flipper length and mass. The chronological split uses 109 rows for initial fit (2007), 114 for development (2008), and 119 for held-out evaluation (2009). Two source rows lacked required measures. Family or individual identity is not encoded; this measures later observations, not guaranteed identity separation.

On 119 held-out rows, the development-selected full morphology model classified 115 correctly. Bill-only classified 107, size-only 88, and training majority 52. The models were refit on 223 pre-holdout observations after selecting features. Never uses sex, island, or year as prediction features.

Functional reference: [Hugging Face Evaluate](https://huggingface.co/docs/evaluate/index) documents reusable model evaluation; BenchFold is a fixed offline case with its own frozen chronological split.

[Provenance](../../releases/benchfold/v0.1.0/PROVENANCE.md) · [Weights](../../releases/benchfold/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/benchfold/v0.1.0/verified-run/evaluation.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
