# LocalBatch v0.2.0

LocalBatch is the complete single-workstation offline batch-inference product
for SW-09-07, Model-serving infrastructure. Register and pin supported model
formats, queue persistent jobs, operate atomic groups, compare version impact,
approve a version promotion, export source-aligned CSV/JSONL results, back up
and restore the workspace, and replay the original pinned results. It
supports the original WeightVault F64 and SparseLoom sparse JSON formats
without network, API keys or external dependencies. Python 3.11+ with SQLite
deserialize support.

## Start from a clean download

```
python -B deployment_quickstart.py demo-run
python -B localbatch.py demo-run/workspace.sqlite inventory
python -B -m unittest discover -v
```

The full journey registers four original model-version packages, processes
4,213 original held-out rows in five datasets, independently verifies every
native output, exports the receipt and results, promotes comparison versions,
backs up and restores the database, and checks byte-exact replay. Choose a
fresh output directory. See [quickstart](QUICKSTART.md), [native contracts](REFERENCE.md),
[upstream model reuse](MODEL-REUSE.md), and [provenance](PROVENANCE.md).

## Operate your own supported local models

Use independently verified package digest and native input format:
```
python localbatch.py jobs.sqlite init
python localbatch.py jobs.sqlite register ranking 1 PACK_DIRECTORY --pin TRUSTED_MANIFEST_SHA256
python localbatch.py jobs.sqlite promote ranking 1
python localbatch.py jobs.sqlite submit april-review ranking input.json
python localbatch.py jobs.sqlite run april-review
python localbatch.py jobs.sqlite result april-review
```
See [group admission](GROUP-SUBMIT.md), [group scoring](GROUP-RUN.md),
[compatibility gates](GROUP-COMPAT.md), [guarded promotion](GATED-PROMOTION.md),
[shadow approval](SHADOW-REVIEW.md), [bulk inputs](BULK-FILES.md),
[export](BULK-EXPORT.md), [backup and restore](WORKSPACE-BACKUP.md). Full
development continuity is in [workflow history](WORKFLOW-HISTORY.md).
This is a local offline application, not hosted or distributed serving.

## Qualification and performance

Historical v0.1.0 native baseline, prepared source fixture instructions,
and exact receipts are retained in REFERENCE.md, PROVENANCE.md and evidence/.
Use `python -B benchmark.py --loops 5` to measure the two original native
job routes. Run `python -B benchmark_bulk.py --loops 5` for the full paired
4,213-row, five-dataset group scoring paths including matching fresh group
and direct native inference. Timing varies by machine; see evidence/bulk-performance.json.
Warm Python allocations and cold single-process RSS are different measures.

This v0.2.0 is an additive full-product upgrade of the original
[LocalBatch v0.1.0](https://github.com/mitty93-lang/StackWeft/tree/0b06375483d33ca2ddc90c5273ac53a1ac9b8eda/releases/localbatch/v0.1.0),
not an extra model or new catalogue entry. Adam Joseph Rivers, CEO & Founder,
Synthicsoft Labs LLC. First-party v0.2.0 additions: LicenseRef-NULLIFY-Attribution-1.0;
https://github.com/mitty93-lang/NULLIFY. Full exact license included, previous
MIT grant and original data rights preserved. See LICENSING.md and PROVENANCE.md.

All 40 original and additive native integration tests passed (140.654 s).
The current matched bulk benchmark used five fresh groups and all 4,213
rows, with exact native parity on every trial. Cold bulk p50 438.52 ms,
p95 645.26 ms, 9,073.85 rows/s; cold five direct CLI baseline p50 466.78
ms, p95 517.61 ms, 8,805.88 rows/s. Warm fresh durable group p50 357.51
ms, p95 406.57 ms, versus warm resident native p50 16.01 ms, p95 21.54 ms.
These measured sample statistics are hardware-dependent and do not establish
a speed advantage. The benchmark receipt includes memory measurements.
Rebuild the package with `python -B package_release.py ../LocalBatch-v0.2.0.zip`.

Original published archive SHA-256:
46137aea703d61b9dd52244f8c490d736730a5a42aa3eec6b9e0e4d6a5418ed0.
Prior tested integrated candidate:
932dbd682640e684d94111e03a3c81e7e00f60a10fd8a7cb9711044422c8f927.
