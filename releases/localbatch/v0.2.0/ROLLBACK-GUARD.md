# LocalBatch guarded rollback — SW-09-07
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

A local ML operator can inspect a planned rollback, review its two immutable model pins and switch event, then apply it only if the inspected switch still exists. A stale plan cannot reverse a later switch, even when the same versions are active again. Two concurrent applies of the same plan perform precisely one rollback; the second is rejected. Jobs already queued retain their original version.

Inspect and save a plan against the existing offline LocalBatch registry:

    python -B guarded_rollback.py workspace.sqlite inspect MODEL > rollback.json

Review the JSON and obtain its approved SHA-256 independently. Apply against the same registry:

    python -B guarded_rollback.py workspace.sqlite apply rollback.json --pin APPROVED_SHA256

A nonzero exit means the requested rollback did not occur. A successful return includes the committed switch event and plan digest. This is an explicit operator command, not a remote service or an authorization/authentication mechanism.

Reproduce:

    python -B -m unittest -v test_guarded_rollback test_impact

Both native formats, all five original held-out batches, 4,213 restored rows, exact direct native output parity and preserved previous committed receipts. Two concurrent attempts per format: one succeeds and one rejects. Tested stale ABA switch, wrong plan pin, and replay rejection; queued comparison job remains comparison. Existing impact test remains unchanged. See GUARD-RESULT.json and GUARD-TESTS.txt.

The original LocalBatch rollback changes the current version to the previous version; this adds a compare-and-swap guard with exact switch-event identity, independent plan digest, artifact verification and a transaction. It is distinct from impact analysis, paired rollback rehearsal, receipt-only checks and offline backup qualification. Existing public registry source remains unmodified. Private candidate, pending separate exact-candidate maintenance review.
