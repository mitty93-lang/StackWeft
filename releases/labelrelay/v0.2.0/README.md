# StackWeft LabelRelay Annotation Desk v0.2.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

## About
LabelRelay is a local, persistent human-review application for handwritten-digit annotation datasets. Its existing fitted digit model produces a prioritized queue of normalized pen-coordinate examples. The annotation desk lets a reviewer inspect the next unresolved item, enter or clear explicit digit decisions, resume after restart, reject stale concurrent edits, and export a receipt tied to the original case batch and model. The reviewer makes the label; the model never confirms one. Useful for education and reviewing digit-classification data, not writer identification.

## Quick start
Extract the ZIP, Python 3.10+, standard library only:
```
python annotation_desk.py init review.db verified-run/example.json
python annotation_desk.py status review.db
python annotation_desk.py label review.db 0 CASE_ID 1
python annotation_desk.py status review.db
python annotation_desk.py export review.db 1 partial.json --partial
```
Replace CASE_ID with the exact next ID shown in status. The status object contains the revision, remaining count, next coordinate vector, suggestion and alternatives. Decide the digit yourself, then use the latest revision and the target ID. The sample begins with 12 unresolved rows. Partial export requires an explicit flag; complete export requires all rows reviewed. The file is created only at a new path. Use `clear review.db REVISION CASE_ID` to remove a previous decision or another label command to correct it; both record a new history event. The original examples and baseline queue/finalization commands remain available in LEGACY-README.md.

## Input and storage
Supported cases use the existing labelrelay.cases.v1 schema, 1–10,000 unique IDs and 16 integer values in [0,100] per example (eight x,y pairs). The bundled approved weights are data only. A local SQLite database stores batch, queue and revision history; transactions and expected revision checks prevent concurrent stale overwrites. Replay verifies the exact queue against the original batch and pinned model, event IDs and chain digests. The hash chain detects accidental or uncoordinated changes, not a malicious rewrite of the entire database. Save export hashes independently when handing labels to another reviewer. Only explicit labels appear in exported native receipts. All input stays local; no listener, account, live pen capture or model training from reviewer decisions.

## Verification
Run `python -B -m unittest -v`, `sha256sum -c SHA256SUMS`, and `python package_release.py ../rebuilt.zip`. The seven integration tests include exact replay of the eight published example labels into the native receipt, partial/complete export, clear and relabel, concurrent stale rejection, chain mismatch and the CLI; the thirteen original tests remain. All six original verified-run files were independently byte-compared after freshly rerunning the pinned source archive. Original model, all six original verified-run files, source, model card and source attribution are retained exactly. See PROVENANCE.md for the original UCI source and reproducible training command. This is an application upgrade over an existing fitted model, not a new trained release.

First-party custom attribution license: LICENSE-SYNTHICSOFT-ATTRIBUTION. Original MIT permissions retained in LICENSE; data authors and CC BY 4.0 are recorded in PROVENANCE.md and NOTICE. Complete upstream dataset archive is not bundled.
