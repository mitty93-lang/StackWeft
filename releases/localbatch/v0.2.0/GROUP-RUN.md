# LocalBatch atomic native group execution (SW-09-07)
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

A reviewed group request is submitted through group_submit.py, which
returns a durable receipt binding every member to its original model
version. Independently retain the packet SHA-256 and exact submission
receipt SHA-256. To complete the group with one command:

    python -B group_run.py workspace.sqlite packet.json --pin APPROVED_PACKET_SHA256 --receipt-pin SUBMISSION_RECEIPT_SHA256

All unfinished jobs are executed and committed in a single local
transaction after every native input, registered model and previously
completed result has passed verification. An existing complete
member is replayed and verified; it is not rewritten. If the second
or any later write fails, all new writes are rolled back. Existing
already-complete members retain their prior state. The separate
group_export.py command can then retrieve the complete verified data.

Five native batches with 4,213 held-out rows match their original native
CLI outputs exactly, even after both active model versions are changed.
An injected second-job update abort leaves the preexisting one completed
member and four queued members unchanged. Two simultaneous group runs
return byte-identical receipts with one final group state; replays do not
create new jobs. Wrong approval pins and an altered prior result with a
recomputed hash fail closed. The group export subsequently verifies
all original model outputs. This holds the local writer transaction
through bounded native computation and has no managed service or
arbitrary executable model support.

    python -B -m unittest -v test_group_run test_group_export test_group_submit test_group_promote test_receipt_status test_group_receipt test_group_rollback test_guarded_rollback test_impact
