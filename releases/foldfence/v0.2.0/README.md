# FoldFence Studio v0.2.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Purpose and scope

FoldFence Studio helps local dataset curators and ML evaluation teams find exact repeated feature records, identify declared train/test leakage and label disagreements, inspect quarantined groups and record explicit decisions about which original row (if any) to retain. It creates a portable evidence package without overwriting the input or changing any feature, label or fold. This is the StackWeft SW-04-02 Data deduplication offering, benchmark reference SWO-0170 Hugging Face DataTrove (https://github.com/huggingface/datatrove). It implements a local keyed CSV review workflow, not the distributed processing, text deduplication, model evaluation or large-scale orchestration of DataTrove.

## Architecture

CSV + independently supplied SHA-256 + explicit comparison settings
  -> unchanged FoldFence parser and exact group audit
  -> SQLite immutable run (source bytes, settings, report)
  -> human review (report row identifiers, append-only revisioned selection history)
  -> independently pinned current history
  -> fresh ZIP (retained original rows, original report, decisions, receipt, checksums).

The command-line application and local HTTP form interface share the same validation and persistence functions. Each run's identifier is the SHA-256 of the canonical JSON array of the source digest and settings. Source data and report are revalidated upon review, decision and export; identical imports reuse the run. The database stores full local source bytes, not an anonymized copy. Review output lists source row ordinals rather than displaying raw data values. A human may inspect those exact rows in the original CSV in their chosen editor. No implicit decision, automatic label correction, fold assignment or semantic similarity.

## Installation and quickstart

Use Python 3.10+ with sqlite3; standard library only. Extract to a writable local folder. Check the package SHA256SUMS, run:

    python --version
    python -c "import sqlite3; print(sqlite3.sqlite_version)"
    python -B studio.py --help
    python -B test_studio.py
    (cd legacy && python -B -m unittest -v)

For Windows use py -3 and change into legacy/ before running its tests. Set working directory to this extraction. Keep database and exports in a trusted local directory.

Compute the original fixture digest:

    python -c "from pathlib import Path; import hashlib; print(hashlib.sha256(Path('legacy/fixtures/wine-excerpt.csv').read_bytes()).hexdigest())"

Save action objects below in JSON files, substituting the exact digest and later IDs returned by the program. All CLI actions use:

    python studio.py --db review.sqlite action ACTION args.json

Begin with ingest, then review, decide, review again, and export.

## Action reference and example

ingest:

    {"file":"legacy/fixtures/wine-excerpt.csv","expected_sha256":"REPLACE","settings":{"key":null,"label":"quality","split":"demo_fold","delimiter":";"}}

file is a local path. expected_sha256 is the lowercase SHA-256 of exact input bytes. settings has exactly four fields: key is null for all columns except label and split, or an ordered list of unique selected header strings; label and split are column name strings or null; delimiter is comma, semicolon, tab or vertical bar. A blank required cell, duplicate header, inconsistent row length or invalid settings holds the import. Input limit is 128 MiB, one million rows, 256 columns, 128 KiB per field; memory use can exceed input size. Use comfortably smaller data on limited systems.

review:

    {"run":"REPLACE"}

Returns run, report, history and history_sha256. In the measured excerpt, rows 1 and 3 are exact feature matches, intentionally assigned opposite demonstration folds. Output summary: input_rows=4, retained_rows=2, quarantined_rows=2, cross_split_groups=1, duplicate_groups=1, conflicting_label_groups=0. Group ID is the first source data-row number (header excluded).

decide:

    {"run":"REPLACE","group_id":1,"selection":3,"expected_revision":0,"reason":"Example only: retain original row 3"}

Selection is a positive integer source row belonging to that exact quarantined group, or null to exclude the entire group. Revision zero is for a new group; read current history and supply the latest revision for later changes. Reason is a nonempty string of at most 500 characters. Selection is an explicit operator choice, not proof of a correct label or validation split. For a revised decision choose another permitted row or null; old history is kept. The safe non-quarantined rows follow the original FoldFence first-row rule.

list: {} displays existing run IDs and summaries.

export:

    {"run":"REPLACE","output":"reviewed.zip","expected_history_sha256":"REPLACE"}

Read review again and copy its exact current history SHA-256. Export requires every quarantined group to have a recorded selection or exclusion and the supplied history digest to match. Existing output is never overwritten. The archive has retained.csv, audit.json, decisions.json, receipt.json and SHA256SUMS. In the example, retaining row 3 yields exact original values from rows 2,3,4 in that order (3 retained). A revised exclusion yields original rows 2,4 (2 retained). Exact subsets do not preserve the original CSV quoting representation; original unchanged bytes remain in the database. Check retained CSV digest against receipt and all four hashes against manifest. Use caution when opening user-supplied formula-like cells with spreadsheets. No spreadsheet code is evaluated by this app.

## Interactive local workflow

Start:

    python studio.py --db review.sqlite serve --port 8793

Open the printed numeric localhost URL in a local browser. The root page lists runs; each action form has an editable JSON example. Supply the actual source path and digest, then copy the new run ID to Review. Inspect row IDs in a trusted local tool; enter the group ID, selection, revision and short reason in Decide. Submit Review again to obtain the updated history digest. Enter a fresh output path and the history digest in Export. Close the server with Ctrl+C. There is no server-side file upload, public hosting, authentication for multiple users, model inference or network integration. Both methods persist to the same selected SQLite database across restarts. Service binds numeric loopback only and requires exact origin, host and local page token on writes. This is a trusted single-user machine application; do not expose the port or proxy it. The native HTTP test uses real form GET/POST and no graphical browser.

## Configuration, security and recovery

Use --db to choose a new or existing SQLite file. Use --port 0 to ask the OS for a free port. Start with a new database, not an unrelated database. Store it and its backups in an approved private directory. Audit inputs may include source values; reasons may include operator text. Keep reasons minimal and avoid confidential data. Stop application processes and make a local copy of the database before transferring it. Restore a backup by using its path; source and report digest verification is performed when reopening actions. This release does not migrate or synchronize databases, authenticate reviewers, sign receipts or prevent a privileged filesystem user from altering multiple local artifacts. Local hashes are integrity checks, not identity or proof of authorization.

Exit code 0 means operation completed. Exit 2 means held due to malformed input, wrong digest, stale state, missing group, invalid selection or existing target. HTTP returns 400 on rejected operations, without disclosing error detail. Duplicate JSON object fields (including nested settings), nonfinite constants, and malformed persisted decision histories reject. Existing history is validated for known quarantine groups, contiguous revisions, permitted selections and explicit reasons before review, a new decision or export. A held export does not reserve or produce an output file. Retry by reopening the exact run and reading current revision/hash, or choose a fresh output. If port is occupied choose a different port. If memory is inadequate choose smaller permitted files, preserving comparison groups; independent chunks can miss cross-chunk duplicates. No cloud or distributed parity claim.

## Reproducible qualification

The clean integration test exercises native CLI ingest/review, idempotent import, exact original report, held unresolved export, out-of-group and Boolean selection denial, stale revision/history rejection, selected source-row export, byte-identical rebuild, existing-output rejection, HTTP forged token rejection in Python optimized mode, explicit revised exclusion and database restart. Additional regressions reject duplicate-field actions in both CLI and native HTTP, and independently corrupted database histories with an out-of-group row or revision gap; neither can create an export. Rebuild exact source archive using `python package_release.py NEW.zip` after manifest verification. The unchanged nine legacy tests also run, including 20,000-row replay of existing measured values, not 20,000 independent measurements.

## Previous version and rights

Original FoldFence v0.1.0 is preserved under legacy/ (including original README, source, qualification results, fixtures, checksum and license). Public upstream package: https://github.com/mitty93-lang/StackWeft/blob/main/releases/foldfence/StackWeft-foldfence-v0.1.0.zip ; verified Git blob 44ae99c20b8f8febb7b2964b82675957bf555024; ZIP SHA-256 4c8be2026a0a1e790c6cb152411d92bab7163fc67455cb793a5e3ff72d9f2914. Dataset Wine Quality, Cortez et al. (2009), DOI 10.24432/C56S3T, CC BY 4.0; source rows 1,2,5,19 with normalized quoting and demonstration fold added (see legacy/DATA-PROVENANCE.md). No device, model or broader deployment claims. First-party additions carry LICENSE-SYNTHICSOFT-ATTRIBUTION; original MIT software and CC BY 4.0 data rights remain intact. Credit: Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
