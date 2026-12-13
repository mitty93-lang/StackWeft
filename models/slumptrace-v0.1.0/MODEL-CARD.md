# SlumpTrace · Laboratory fresh-concrete flow review · v0.1.0

**Purpose.** Inspect historical fresh-concrete workability records and estimate measured flow spread in centimeters, as an educational lab benchmark. The model predicts the dataset's FLOW column, not SLUMP, compressive strength, or fitness for construction. Physical material qualification and the governing test protocol are separate from this software.

**Model.** The selected model is radial-basis kernel ridge regression over seven standardized ingredient measurements, with full portable fit coefficients and anchor feature vectors in [verified-run/weights.json](../../releases/slumptrace/v0.1.0/verified-run/weights.json). The release also contains train-only water regression and constant median baselines. The out-of-fold 80th percentile absolute error is an empirical training diagnostic, not a calibrated interval.

| Reserved dataset IDs 79–103 | Rows | Mean absolute error (cm) | Root mean squared error (cm) |
| --- | ---: | ---: | ---: |
| Seven-ingredient model, unguarded evaluation | 25 | 14.60 | 15.83 |
| Water-only linear baseline | 25 | 12.63 | 14.08 |
| Median baseline | 25 | 19.20 | 22.40 |

I-Cheng Yeh's [UCI Concrete Slump Test](https://doi.org/10.24432/C5FG7D) records 103 genuine laboratory experiments. The first 78 dataset IDs alone selected the kernel and regularization using five fixed mixture-group folds, then fitted the final model. The final 25 IDs were reserved, with zero intersecting ingredient vectors (exact equality). The source describes an initial 78 and a later 25; this evaluation uses the explicit highest-ID partition, not an independently timestamped production trial.

Only 13 reserved records passed the packaged ingredient-range guard. In that subset the experimental and water-only MAEs were 13.28 and 12.22 cm respectively. The full test evaluation above is shown without the gate for like-for-like comparison. The experimental candidate did not beat the better baseline. No coefficients or split settings changed after evaluation; the user-facing review now defaults to the better-evidenced water-only model, keeping the separately labelled experimental result for comparison. See [verified-run/evaluation.json](../../releases/slumptrace/v0.1.0/verified-run/evaluation.json) for row-level predictions, flags, identities and exact metrics. 

**Similar documented capability.** [Vertex AI AutoML tabular regression](https://cloud.google.com/vertex-ai/docs/tabular-data/classification-regression/overview) predicts continuous targets from tabular feature data. SlumpTrace is a single local historical regression workflow, not a replacement for that platform. There is no benchmark against Vertex AI.

**Reproduce.** `python train.py replay` fetches the pinned authentic source, checks both raw hashes, and repeats the fixed partitions and training. See [provenance](../../releases/slumptrace/v0.1.0/PROVENANCE.md). Original code MIT; adapted UCI sample and fitted weights CC BY 4.0 with attribution.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
