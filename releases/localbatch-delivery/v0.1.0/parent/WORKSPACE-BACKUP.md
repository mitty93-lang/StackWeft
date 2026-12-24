# LocalBatch workspace backup and restart (SW-09-07)
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

A local operator can make a consistent SQLite snapshot of model versions,
active switches, pending inputs, committed results, and transaction receipts.
The restore path installs only a new file from a separately retained SHA-256.
It refuses overwrites, unknown schemas, incorrect pins, mismatched registered
model artifacts, queued-input hashes and inconsistent result/transaction receipts.
It uses the SQLite backup API to include committed WAL pages; it never
copies an active file with ordinary filesystem copying.

    python -B workspace_backup.py backup source.sqlite snapshot.sqlite
    python -B workspace_backup.py restore snapshot.sqlite restored.sqlite --pin SHA256_FROM_BACKUP
    python -B localbatch.py restored.sqlite inventory

Keep the snapshot and its independently recorded pin privately. The file
contains queued inputs and model/results data. The restore target must not
exist and must reside on a filesystem with atomic hard-link support.
This verifies file integrity, not encryption, a signature, or recovery
of input bytes already discarded from completed jobs. The native replay
test uses original separately retained inputs to compare all 4,213 outputs.
A copied workspace is a new local instance, not automatic failover.
The bounded snapshot is limited to 128 MiB and a 15-second backup deadline.

Test: python -B -m unittest -v test_workspace_backup
Evidence: four native model versions, four completed batches (3,237 rows),
one queued batch (976 rows), one group-submission receipt, committed WAL event, verified restart and
native outputs on all 4,213 rows. The original pending job remains queued.
Incorrect digest and existing destination reject, as does an unrelated SQLite
schema. Exact previous private checkpoint retained, SHA-256
01166fecdfac318dd46dbe9274f610c2802ec7a4622962845e5878adace14c2e.
No independent release reviewer receipt; private candidate.
