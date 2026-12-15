# RightsPin v0.1.0

Before reusing an open dataset, record what its DOI metadata actually says. RightsPin reads a saved DataCite DOI-list response, normalizes supported SPDX and Creative Commons identifiers/official URLs, distinguishes missing, unrecognized, inconsistent, multiple and mixed declarations, and produces a SHA-256 evidence receipt for each DOI.

```sh
python rightspin.py audit data/good.json --gate
python rightspin.py audit data/review.json --gate
python rightspin.py audit data/good.json --gate --allow CC0-1.0 --allow CC-BY-4.0
```

The second command exits 1 and emits the complete review report. Exit 2 signals invalid input. Use `--pin <sha256>` to require exact input bytes. The review policy is caller-defined; an empty allowlist checks declaration clarity only, while a nonempty list also checks the declared ID against allowed IDs. Treat a missing or mixed declaration as a review task, not a license. RightsPin never visits URLs, signs consent, modifies DOI records, or determines whether a declaration is legally valid.

**Research model:** a complete fitted metadata-only triage model is distributed for reproducible measurement. It underperformed the majority baseline on unseen DOI prefixes, so the gate does not use it. See the model card for metrics and input definitions.

Requires Python 3.10 or newer. [About the public data and code](PROVENANCE.md) · [Model card](MODEL-CARD.md). StackWeft SW-03-04, dataset-rights evidence receipt subset; no person-based consent management or identity collection.
