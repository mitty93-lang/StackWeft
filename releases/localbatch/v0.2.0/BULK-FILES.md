# LocalBatch pinned input-file scoring (SW-09-07)
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Score a set of local dataset files directly with the existing version-pinned
native model registry. The manifest defines dataset filenames and SHA-256
values, native model names, versions and manifest pins. Supported formats
are native JSON rows and strict WeightVault CSV with header
type,hour,weekend (hour 0–23, weekend true/false). Files are ordered as
listed. The command validates the entire file set before admission,
assembles deterministic native chunks, atomically executes and returns one
merged output per model plus ordered source-file digests and counts.

    python -B bulk_files.py workspace.sqlite dataset_directory manifest.json --pin MANIFEST_SHA256

Manifest schema stackweft.bulk-files.v1, batch ID, and inputs list. Each
input specifies model, version, model_pin and files; each file entry has
name, format (native-json or weightvault-csv), sha256. Only bounded
regular files beneath the specified directory are admitted. Exact manifest
replay is idempotent; changed manifest is a different submission.
No remote inference, arbitrary file paths, or code execution.

    python -B -m unittest -v test_bulk_files test_bulk_score

Integration evidence: 237 SparseLoom JSON rows and 3,976 WeightVault CSV
rows exactly match separately invoked native reference CLIs. Altered file,
unsafe filename and malformed CSV reject. Repeated delivery byte-identical;
original atomic bulk tests also passed. Two native tests.
Parent private checkpoint SHA-256
f79641d067605ac54bbb9fc2f1d2237f96994c28554e8ba13469dbb3b6e93029.
Private candidate, independent release review pending.
