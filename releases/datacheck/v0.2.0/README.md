# StackWeft DataCheck Studio v0.2.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Catalogue SW-04-05 Data quality validation. Named catalogue offering SWO-0080 GX Core; additional listed offerings SWO-0290 Soda Core and SWO-0440 Pandera. This is a distinct local fictional CSV quality-contract review product, not a reproduction of those provider products or claim of their full feature parity.

## Purpose and intended users
DataCheck Studio helps instructors and analysts teach structured data quality, reproducible contract validation and explicit review of errors. It accepts a fictional keyed CSV dataset plus a declared quality contract, evaluates exact aggregate rule outcomes, stores an immutable versioned evidence packet, generates a local report and lets an operator acknowledge its findings. This is separate from SnapshotLoom's keyed version comparison, FoldFence's split leakage checks, TrialStamp's experiment tracking, BenchFold's prediction evaluation, CanaryWeft and LexBridge. It neither runs a model nor analyzes real identifiable records.

The original native SnapshotLoom v0.1.0 strict CSV parser and raw/semantic fingerprint are preserved as a component. DataCheck adds actual quality rule evaluation, exact schema comparisons, explicit contract row limits, aggregate reports, versioned contract/data evidence and controlled reviewed portfolio export. All input is fictional classroom data; nonblank string data and key values require fictional- prefixes. No external data retrieval or personal records, deployment, service connections, monitoring or enforcement.

## Main features
- Explicit exact SHA-256 intake for contract JSON and keyed CSV; preserves raw bytes and validates native parser. Bound columns/date-independent checks and expected current revision prevent stale writes.
- Immutable full contract+data snapshot history in local SQLite. Canonical contract hash and native CSV semantic hash reject a repeated equivalent pair, even when JSON formatting or CSV column/row order differ.
- Explicit expected column set; required columns absent and unexpected columns shown as findings. Native key headers required for intake. Duplicate or empty keys are invalid input rather than partially accepted rows.
- Four declarative per-column rules: required (nonblank), inclusive integer_range, enum (fictional literal set), unique (all rows in groups of repeated values count as failures); exact global row count minimum/maximum. Missing target column gets missing_column rather than a false pass.
- Aggregate rule results only: failed/evaluated row counts, statuses, row count and schema drift. No raw values, row keys or row-level fingerprints in exported review. Exact source/semantic hashes remain for local verification, not anonymization.
- Store content-addressed native-quality result. Explicitly acknowledge the current review digest even when held; acknowledgment records receipt of findings, not readiness or acceptance of flawed data. Later revision requires its own acknowledgment.
- Deterministic JSON/CSV/printable HTML report ZIP. Reopen exact original contract/data in retained workspace and replay native parser and rule engine; verify archive byte for byte. Previously reviewed history remains reproducibly verifiable.
- Separate committed typed ordered-row digest and counts covering packet/review/acknowledgment rows; validate prior pin before each action, atomically reseal additions. Deleted latest packet cannot revive stale acknowledgment. This is internal consistency, not tamper-proof storage or protection from wholesale replacement of database and seal.

## Installation and preflight
Python 3.10+ with standard library SQLite. Extract source ZIP into a new writable directory. No packages, accounts, services, administrator rights or network needed.

    python --version
    python -c "import sqlite3; print(sqlite3.sqlite_version)"
    python studio.py --help
    sha256sum -c SHA256SUMS
    python -B -m unittest -v test_studio

Windows users substitute py -3 and Get-FileHash -Algorithm SHA256. Verify the external trusted package SHA and source manifest. The unchanged native SnapshotLoom component and tests remain available under native/.

## Executable full workflow
From the extracted directory in a POSIX shell:

    python studio.py class.sqlite init
    C=$(sha256sum examples/contract.json | cut -d' ' -f1)
    D=$(sha256sum examples/rows.csv | cut -d' ' -f1)
    python studio.py class.sqlite intake 0 examples/contract.json examples/rows.csv "$C" "$D"
    python studio.py class.sqlite review 1

The fictional sample has three keyed rows. Exactly one row has missing category, one fails allowed category enum, one exceeds integer range and two belong to one repeated code group. Row count is within range and schema columns match, but ready remains false. The report identifies each exact rule and aggregate failure count, without displaying any row IDs or values.

Capture the exact review digest:

    RUN=$(python studio.py class.sqlite review 1 | python -c 'import json,sys;print(json.load(sys.stdin)["review_sha256"])')
    python studio.py class.sqlite approve "$RUN"
    python studio.py class.sqlite export "$RUN" reviewed-quality.zip
    python studio.py class.sqlite verify "$RUN" reviewed-quality.zip
    python studio.py class.sqlite list

This records acknowledgment of the actual report including all unmet rules. It does not change the CSV, grant an approval to use poor quality data, or alter the ready flag. Open report.html or quality.csv locally. review.json includes exact source fingerprints and aggregate findings. The exported ZIP includes no source records, contract rule value literals or independent user credentials.

## Revision and corrected review example
In a new copy of the declared CSV, change the fictional row 2 score to 90 and its code to fictional-z, and set row 3 category to fictional-b. Recompute the exact new CSV hash and submit it with expected revision 1 and the original contract/hash:

    python studio.py class.sqlite intake 1 examples/contract.json corrected.csv "$C" "$(sha256sum corrected.csv | cut -d' ' -f1)"
    python studio.py class.sqlite review 2

All four rules pass now and ready is true. Old revision's acknowledged report still verifies unchanged, and new review needs distinct acknowledgment. Changing only raw row or column order or JSON spacing doesn't count as new normalized contract/data. An explicitly changed contract creates a new review context even on the same dataset. A structurally valid CSV without code column produces missing_column for the unique code rule and a schema mismatch; it is not a silently accepted missing check.

## Data contract and architecture
JSON exact top-level fields: contract_id (fictional- prefixed opaque label), keys (one or more unique header labels), columns (1–32 exact expected labels), rules (1–64), row_count_min, row_count_max (0–2048). Keys must be among expected columns. Rule IDs/columns are 1–40-character safe identifier labels, no free text. Every rule has id, column, kind. Kind required and unique have no extra keys. integer_range adds min and max inclusive bounded integers from −1e9 to 1e9. enum adds one to 32 unique fictional- labels. Integer value syntax is a signed ASCII integer without redundant leading zeroes except zero; any nonblank nonnumeric value must be an opaque fictional- identifier. Key values must always be fictional- IDs. Blank/whitespace-only cells can be tested by required or enum. Unique rule counts every occurrence of each repeated value, including blank strings, rather than counting only duplicates beyond the first. All rules evaluate all rows independently and a row can fail multiple rules; failure counts should not be added as unique rows.

Input files maximum 256 KiB each, 2048 rows, 32 CSV columns, 80 characters per cell. Native parser validates UTF-8 CSV, unique valid headers, row widths, duplicate/empty keys and exact semantic fingerprints. Structurally malformed CSV fails intake. Contract constraints determine semantic readiness in a separate review. Up to 128 packets/reviews/acknowledgments retained.

    exact contract JSON + CSV bytes -> immutable local packet
                                  -> native strict keyed parser/hash
                                  -> declared schema and rule validation
                                  -> aggregate saved review
                                  -> explicit acknowledgment
                                  -> deterministic JSON/CSV/HTML review ZIP

SQLite stores raw contract/data packets and aggregate results. Separate seal covers typed ordered row content and counts. Every action verifies existing source, contract/data semantic identity, record lineage and exact review result by native replay. Stale or corrupt data never silently resets. No actual dataset correction, external search, model execution or downstream deployment.

## CLI reference
General: python studio.py WORKSPACE.sqlite COMMAND.
- init — new local workspace, no overwrite.
- intake EXPECTED_REV CONTRACT CSV CONTRACT_SHA CSV_SHA — exact complete replacement packet, first expected rev 0, validates fictional input.
- list — packet revisions/digests, saved review digest, revision and acknowledgment status.
- review REVISION — run native parser and aggregate quality rules, save deterministic result.
- approve REVIEW_SHA256 — acknowledge exact current review, including held results; no acceptance of unsafe or bad data is inferred.
- export REVIEW_SHA256 OUTPUT.zip — acknowledged reviewed evidence only, exclusive-create.
- verify REVIEW_SHA256 OUTPUT.zip — reconstruct exact approved evidence from current/historical retained original bytes and compare whole ZIP without extracting supplied file.

Success outputs JSON; error exit 2 for malformed inputs, stale or duplicate actions, invalid source/pin, held storage state or existing paths. A review showing failed rules is a successful findings report. No live UI; static HTML prints/read in local browser. No graphical reader qualification.

## Storage, privacy and recovery
SQLite file owner-only 0600 where supported, not encrypted. Store fictional-only inputs and protect workspace permissions. Stop Studio operations before copying a backup; restore into a new path and use list to validate retained history. Portable report includes aggregate findings and hashes, not raw input; independent replay requires retained trusted workspace and exact native source. No automatic database import. Hashes cannot authenticate a person, prove source truth or anonymize low-entropy input. Internal seal detects row changes without matching seal replacement, not a malicious party controlling the whole database.

## Troubleshooting
A pin mismatch means raw source differs: recompute SHA for intended file. Duplicate/empty native row keys or missing key header are malformed input; correct before registering. A missing non-key expected column is a visible quality finding. A nonfictional identifier is rejected; use opaque synthetic records, not actual personal data. A ready=false report remains usable as review evidence; revise source and register a new version to see corrected outcomes. Existing output paths are protected. On failed seal/manifest use trusted backup, not edits to evidence to bypass validation. No network fallback.

## Qualification and versioning
    python -B -m unittest -v test_studio
    (cd native && python -B -m unittest -v)
    python package.py ../StackWeft-DataCheck-Studio-v0.2.0.zip

Integrated tests cover all rule outcomes, held review acknowledgment, selected redacted evidence and historical exact replay; missing expected columns; semantic duplicate reordered CSV; raw pins and fictional-only input; stale acknowledgment and removed latest packet; deleted acknowledgment; forged rehashed/resealed result rejection. Six unchanged native SnapshotLoom tests separately qualify original strict parser and semantic hash. Package verifies listed members, fixed timestamps, sorted paths, deterministic DEFLATE; excludes local databases, generated review outputs and caches.

Version 0.2.0 is first integrated quality studio and extends the original public parser only as component. Prior SnapshotLoom packages remain unchanged. DataCheck is a local category-native quality contract application, not full GX Core/Soda/Pandera parity.

## Creator and rights
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Original SnapshotLoom component exact prior catalogue-v0.1.27 source and original MIT rights/notices preserved. Native source SHA and original file provenance are in PROVENANCE.md. Canonical LicenseRef-NULLIFY-Attribution-1.0 applies to new additions. This candidate is for independent review before public publication. No public write, service or commercial activity occurred.
