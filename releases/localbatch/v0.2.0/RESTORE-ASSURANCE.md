# LocalBatch restored-group native comparison
SW-09-07 | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Following a reviewed group restore, a model operator can submit new
jobs with the same original inputs and verify that their native outputs
match the earlier pinned batch. Submit and execute the new group using
group_submit.py and group_run.py. Independently review an approval JSON
with schema stackweft.restore-assurance.v1, restore_approval_sha256,
restore_receipt_sha256, before and after (each with packet_sha256 and
receipt_sha256). Pin the approval bytes.

    python -B restore_assurance.py workspace.sqlite before.json after.json approval.json --pin APPROVED_SHA256

The read-only verifier checks the current switch events, exact restore
receipt, native replay of each independently pinned group, full model
coverage, separate job IDs, identical input and model pins, and exact
output bytes. It does not switch or modify the registry. The approval
identifies which two groups are being compared; job IDs alone do not
establish timing. The integration test actually executes the new jobs
after restore and compares 4,213 rows across five native jobs. It also
rejects a wrong approval and a subsequent superseding model switch.
No model accuracy or frontier qualification is inferred.

    python -B -m unittest -v test_restore_assurance test_gated_restore
