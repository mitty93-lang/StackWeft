# SnapshotLoom Studio 0.2.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

A private local dataset version library for researchers and analysts who need to track reviewable versions of keyed CSV datasets. Store exact CSV bytes with a validated SHA-256, preserve each version and its declared parent, compare semantic row/schema changes, maintain revision-guarded named review refs, restore historical bytes without overwriting, and export the selected dataset as a portable ZIP. No cloud, model execution or Git/DVC protocol implementation.

Catalogue SW-04-04 Dataset versioning, named offering SWO-0012 DVC. Official reference https://dvc.org/doc describes versioning data, data registry, remote stores, pipeline and experiments. This product focuses on local keyed CSV lineage and recovery; it does not provide DVC protocol, Git remotes, cloud syncing, arbitrary large-file or pipeline orchestration.

## Architecture and persistence

The original native SnapshotLoom v0.1.0 parser and diff engine is preserved unchanged under legacy/. Studio adds a SQLite database storing datasets(name,ordered key columns), versions(dataset,numeric version,parent,exact raw bytes,raw hash,semantic hash,note) and refs(dataset,name,version,revision). User actions go through validation and transactions; comparisons and restores reopen and revalidate the stored raw and semantic hashes. Named refs are review labels, not approvals or deployment. A version's parent is explicitly selected; new branches are allowed. The export contains the version graph, refs and exact CSV payloads; no automatic import or merge is provided.

## Install and preflight

Extract into a fresh writable folder; Python 3.10+ with sqlite3 (standard library). No package installs. Verify SHA256SUMS and run:
```
python --version
python -c "import sqlite3; print(sqlite3.sqlite_version)"
python snapshot_studio.py --help
python -B test_studio.py
(cd legacy && python -B -m unittest -v)
```
On Windows use py -3 and execute the legacy unit command after changing to legacy/. No graphical browser or cloud provider qualification.

## Complete workflow

Run `python snapshot_studio.py --db review.sqlite serve`, open the printed numeric loopback URL, and use the local forms. Enter Create with a new dataset name and ordered key columns. Compute SHA-256 of your chosen input, then Add the local path, digest, and an optional note; first parent null. Add a distinct second version with explicit parent 1. Compare 1 and 2; review added/removed/changed key hashes, and optional source values. Move a ref such as reviewed to version 2 and optionally roll it back to version 1 using the ref's current revision. Restore an exact version into a new path; Export your version library into a new ZIP. Reopen the same database to continue.

CLI alternative: all actions use `python snapshot_studio.py --db review.sqlite action NAME ARGS.json`. Arguments are JSON objects. Use absolute paths when needed. For the bundled samples, hash both files using `sha256sum legacy/snapshot-before.csv legacy/snapshot-after.csv`. Save each following object in a new file and invoke its named action:
- create: {"dataset":"sample","keys":["id"]}
- add: {"dataset":"sample","file":"legacy/snapshot-before.csv","expected_sha256":"REPLACE_WITH_DIGEST","parent":null,"note":"Initial"}; returns version 1.
- add again with snapshot-after.csv, its exact digest and parent 1; returns version 2.
- compare: {"dataset":"sample","before":1,"after":2}; returns totals {"added":1,"removed":1,"changed":1} and schema drift.
- move: {"dataset":"sample","name":"reviewed","version":2,"expected_revision":0}; returns revision 1. Move same ref to version 1 with expected_revision 1; returns revision 2.
- restore: {"dataset":"sample","version":1,"output":"restored.csv"}; returns exact bytes, SHA-256 and version.
- list: {}; returns datasets, versions and refs, without CSV content.
- export: {"dataset":"sample","output":"portfolio.zip"}; returns bytes and SHA-256. Contains versions/N.csv, dataset.json, SHA256SUMS.

`serve --port 8792` default; port 0 selects a free local port. Every action requires JSON file <=64 KiB. Dataset names, refs and key names follow the original ASCII identifier grammar (initial letter/underscore, remaining letters/digits/dot/underscore/hyphen; up to 100). Source files are UTF-8 strict CSV <=16 MiB, 100,000 rows, <=128 unique valid columns and <=16,384 chars/field; exact string values, no automatic conversion. Ordered composite keys allowed; nonempty unique key tuples required. Add requires expected raw SHA-256; existing dataset needs an existing parent, not implied latest. Notes up to 2,000 characters. Compare accepts include_values Boolean (default false); hashes do not anonymize guessable values. Ref revision integer, 0 only at creation. Existing refs need exact displayed revision.

Exit 0 valid action; handled invalid or filesystem conflicts exit 2. HTTP invalid forms return 400. A valid drift report is not failure or a semantic quality verdict.

## Troubleshooting and backup

On stale ref, reopen the current snapshot and review before intentionally updating. If a source pin differs, use the independently verified source instead of changing the pin to conceal drift. If duplicate key or malformed field occurs, fix upstream and register an intentional new version. If restore/export exists, choose a fresh filename. If a DB is locked, stop other writers; keep the numeric localhost URL and fresh token from each browser session, never expose it through a proxy. A genuine local operator is trusted; this is not a multi-tenant or authenticated service.

Both SQLite and exported version archives contain original CSV bytes and notes. Use synthetic or authorized data in a private folder. Do not upload proprietary data. Stop writers before copying a backup of the DB. Retain the versioned source ZIP and separately verify the new backup by opening it and listing versions; a portable export is narrower than a whole SQLite backup. No automatic migration from the original v0.1 utility, which has no native workspace database.

## Original source and verification

Exact original snapshot_loom.py Git blob 19a8215bb3cf3dfa85147eb1f2cdac1b0d06faa6 at https://github.com/mitty93-lang/StackWeft/tree/20560428c0a87b6b8293a72bf0fab81a1a28a2cf/releases/catalogue/v0.1.27; exact original MIT source, notice, synthetic example and tests preserved. New Studio source uses the included Synthicsoft attribution license; retain both license scopes.

The local integration test exercises original before/after fixtures, actual persistence, parent versions, native compare, ref rollback, blocked stale revision and wrong pin, exact old-file restore, deterministic scoped export, and real loopback HTTP form update and fake-token rejection. Original native tests remain independent. No training, model inference, external service or general DVC parity.

### Result interpretation

The native fixture reports one added record, one removed record, one changed shared record, and one added column. The unchanged-key record hashes appear in a review report rather than their source text; the default diff carries stable raw and semantic pins for both versions. A reordering of input rows or columns can change the raw file hash while preserving its semantic content digest. Restoring an older version always returns its exact archived bytes, not a normalized representation. A named ref changes the selected version without modifying any stored dataset version.

The initial sample's create response is {"dataset":"sample","keys":["id"]}. Its first move response is {"ref":"reviewed","version":2,"revision":1}, its rollback move is {"ref":"reviewed","version":1,"revision":2}. Compare returns before and after descriptors, added/removed/changed row references, schema_drift, totals and changes_per_column. Each row reference is a SHA-256 key fingerprint and row fingerprint. The native schema-drift metric separates column addition or removal from common-column value changes, so a column addition alone does not mark every row changed.

The browser is a local form-based interface to the same explicit action objects, with a readout of all datasets, versions and refs. For command-line use save the action objects in separate JSON files. First-run setup initializes the schema automatically, no account setup. Existing DBs from this Studio edition can be reopened; a portable ZIP is independently consumable as plain CSV and JSON plus checksums, not a checkout command. Keep separate backups of the SQLite file. Never overwrite an active DB during restoration.

Validation repair: malformed CSV is rejected with a controlled error (CLI status 2; HTTP status 400). Exact version selectors require positive JSON integers; Boolean, floating-point and string aliases are rejected. Local forms require exactly one value for each of token, action and args, including with Python optimized mode. Native regression tests verify no mutation on rejected inputs.
