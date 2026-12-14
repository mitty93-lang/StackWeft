# QueueWeave model card

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Version 0.1.0.

**Intended use:** Evaluate batch intent labeling and review local support queue assignments for 16 selected BANKING77 categories. No advice, account access, customer authentication, communications or money movement. All assignments are explicit reviewer choices.

**Learned profile:** Complete portable JSON for an inverse-document-frequency weighted sparse category profile. Fixed-size deterministic hashed word, adjacent-word and character trigram buckets. Training-derived support counts and gate threshold are included. Hashed features are not anonymization, and the pattern screen does not identify all sensitive details.

**Frozen benchmark:** Original official train/test files. Filter to the 16 declared intents, discard normalized duplicates and overlapping groups, then reserve dev from the original train subset only. 1,350 fit, 328 dev, 577 holdout; 45 train-overlapping normalized test groups removed. First/three hit counts are 518/566 for expanded features, 513/569 for word-only, and 40 first for majority. The development-only gate (margin 0.15 and at least two fitted buckets) retained 422, 415 first labels correct. These are archive label comparisons, not guarantees of routing accuracy outside the benchmark.

**Replay:** Use the two [pinned original CSVs](../../releases/queueweave/v0.1.0/PROVENANCE.md) into one directory; `python queueweave.py train SOURCES replay` reproduces the six [release outputs](../../releases/queueweave/v0.1.0/verified-run/). [Weights](../../releases/queueweave/v0.1.0/verified-run/weights.json), [evaluation](../../releases/queueweave/v0.1.0/verified-run/evaluation.json) and [source notice](../../releases/queueweave/v0.1.0/NOTICE) are provided. No original query strings are bundled.
