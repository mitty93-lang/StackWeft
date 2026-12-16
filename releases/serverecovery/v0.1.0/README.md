# StackWeft ServeRecovery v0.1.0

Back up a LocalBatch workspace and verify a restored copy before resuming inference. Registered models, queued inputs, and completed result receipts are checked against the database contents. The original is left untouched; incomplete or invalid outputs are never installed as the requested destination.

Use Python 3.11+ with SQLite serialize/deserialize support and a filesystem that supports hard links. See [underlying LocalBatch commands](LOCALBATCH.md) and [source and data rights](PROVENANCE.md).

```sh
python3 serverecovery.py backup workspace.sqlite saved.sqlite
python3 serverecovery.py restore saved.sqlite recovered.sqlite --sha256 <trusted-sha256>
python3 localbatch.py recovered.sqlite status queued-job-id
python3 localbatch.py recovered.sqlite run queued-job-id
python3 -B -m unittest discover -v
```

Keep the returned digest separately from the backup. A digest from the same untrusted source is not independent. This release covers the local single-operator backup/resume portion of SW-12-05; it is not a managed remote service, a production restore, or a model release. It intentionally rejects WAL-mode sources: preserve the database and WAL together until a supported snapshot is available. It does not alter the source’s journal mode.

The clean workflow restores an unchanged result for 237 archived examples and resumes another 1,000 archived inputs; the latter results match the direct native runner. Other checks reject an altered backup, an existing output, an unexpected table even with a matching digest, and a live WAL.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
