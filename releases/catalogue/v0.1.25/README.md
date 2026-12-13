# StackWeft Catalogue v0.1.25 | BatchSpindle

BatchSpindle builds token-budgeted inference batches before a job reaches a model server. It helps model-serving teams group requests with similar input sizes, reserve output tokens and identify jobs that exceed a configured budget. Public source lets teams inspect the padding and reservation math or adapt the plan to their own inference worker.

## Quick start

Extract the ZIP and use Python 3.10+ with no packages to install:

```sh
python batch_spindle.py batch-jobs.jsonl --tokens 128 --items 8
```

The example creates two batches. Batch one contains `caption-01` and `caption-02`, with 92 tokens budgeted: 64 padded input plus 28 reserved output. Batch two contains only `extract-01`. A single oversized job or repeated ID exits 2 without a partial plan.

Each JSONL record needs `id`, `model`, `input_tokens` and `output_limit`. Measure inputs using your serving tokenizer and reserve the output you allow. Jobs from different models are not combined. The default reorder window is 512 jobs; lower it to tighten ordering, or set it to one to keep exact input order. Input is capped at 100,000 jobs and 4,096 bytes per line. BatchSpindle emits job IDs in the order a worker should dispatch them; it does not connect to or run a model.

**Catalogue:** SW-09-03 Batch and cache orchestration. This release implements planning for static batches with explicit padding and output reservation. The catalogue contains 556 evidenced offerings across 30 domains and 181 categories; see `cross-domain-round16.json` for the 30 new records and source links. Source is MIT; linked provider materials retain their own terms.

**Project attribution:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
