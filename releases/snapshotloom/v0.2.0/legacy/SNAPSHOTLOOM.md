# SnapshotLoom v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT.

**About.** Use SnapshotLoom to compare local keyed datasets before training or evaluation. It distinguishes representation changes (reordered rows or columns) from content drift, reports added or removed keys, and lists changed columns for shared rows.

**Quick start.** Python 3.10 or newer; no packages or network.

```sh
python snapshot_loom.py snapshot snapshot-before.csv --key id
python snapshot_loom.py compare snapshot-before.csv snapshot-after.csv --key id
```

The example has one addition, one removal, one shared record change, and an added column. The baseline fingerprint can be supplied as `--expect-before-sha256 HASH`, so a stale input fails before producing a diff. Repeat `--key` for composite keys. Files are UTF-8 strict CSV, optionally with a UTF-8 BOM. Headers are unique ASCII names, keys are nonempty and unique, and cells are exact strings (no numeric or locale inference). Both old and new files are bounded to 16 MiB, 100,000 rows, 128 columns, and 16,384 characters per field. Multiline fields use standard CSV quoting.

The fingerprint is order-independent for rows and columns and includes sorted headers and ordered key-column configuration. Raw SHA-256 is preserved separately. A field present in only one schema is counted as schema drift rather than reported as a value change for every shared key. Reports omit raw row values unless `--include-values` is chosen. Hashes are not anonymization: short or guessable values can be tested against a digest. Only share allowed datasets and audit reports. Exit 2 means invalid input or hash mismatch; `--fail-on-drift` uses exit 3 after emitting a valid drift report. The tool checks local evidence and does not update databases, execute fields or access external sources.
