# LocalBatch receipt status — SW-09-07
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

An operator can inspect a settled, independently pinned SQLite snapshot
and find out whether a previously committed coordinated rollback still
represents the current switch for all of its member models. This command
does not replay a rollback, dispatch inference, or modify the workspace.

    python -B receipt_status.py snapshot.sqlite --db-sha256 SNAPSHOT_PIN --plan-sha256 RECEIPT_PLAN_PIN

After verifying the snapshot and historical receipt, the report checks
the historical model package digests and current switch event for each
member. "current" means the exact original switch is still latest;
"superseded" means a later switch exists; "mixed" identifies a group
with both. A model that left a version and returned to it is superseded
even when the version label matches. The snapshot is read in memory with
query_only enabled, and disk bytes are checked again before output.
Independent pins and a settled snapshot are required. This is a local
consistency review, not authentication of a hostile registry.

    python -B -m unittest -v test_receipt_status test_group_receipt test_group_rollback test_guarded_rollback test_impact

Native SparseLoom and WeightVault registration and rollback tested
current, mixed, same-version ABA, and fully superseded states. Wrong
receipt pin, wrong snapshot pin, transaction sidecar, and corrupted
historical receipt are rejected. Historical parent package retained
exactly, SHA256 76670b9754cd859c6412598ffa7bb4f5cf4fcecaed7668026a1e4640584448db.
Private candidate pending independent maintenance review.
