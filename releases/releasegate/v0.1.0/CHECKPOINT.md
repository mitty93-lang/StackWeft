# ReleaseGate qualification checkpoint — 2026-12-15 16:35 UTC

SW-15-02 Risk and change registers; supports SW-13-06 model regression evidence. Source of truth is the actual CC BY 4.0 CNAE-9 archive DOI 10.24432/C51G7P from Patrick Ciarelli and Elias Oliveira, exact SHA 458957518ec4339e0fc456837a96d44419ef81ae61425a6cdf2451112f18fbaa. Both existing data-only model packs come unmodified from StackWeft LocalBatch e519c0b6365b0f6c6377dc17c166d29c2e18a983; versions are SparseLoom multinomial published and Bernoulli comparison trained previously on the same fit partition. This checkpoint trains no additional models and executes no external code.

Run with standard-library Python 3.10+. From this directory:
    python -B -m unittest discover -v
    python -B releasegate.py replay healthy-result.json models/sparseloom-comparison models/sparseloom-published sl-source.zip
    python -B releasegate.py replay regression-result.json models/sparseloom-published models/sparseloom-comparison sl-source.zip

Observed: 237 withheld observations; 222→225 PASS, 225→222 HOLD (valid failure exit 3). Digest binding verifies original fit and complete hold-out, and both approved runners generate predictions locally. Benchmark measures 11 samples as nearest-rank p95 (the largest of 11) and a separate tracemalloc run; peak covers Python allocations, not all process memory. Replay verifies model results and policy against captured timing samples/summary, not future wall-clock behavior. The local register assigns a hash-chain head; independently pin it to detect truncation or wholesale replacement. It does not auto-promote.

Remaining publication checks: installable archive and source/credits README, actual anonymized source provenance and rights, clean exact extraction and reproducible release seal, stock verifier, guarded public integration, exact canonical GitHub ZIP/CI. No cycle release credit while pending. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
