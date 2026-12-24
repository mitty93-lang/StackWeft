# LocalBatch complete group export (SW-09-07)

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Use after submitting a reviewed multi-model packet with group_submit.py
and running every queued job with localbatch.py. Complete results are
exported as one ordered JSON document only after every member passes
the original packet and submission receipt checks.

    python -B group_export.py workspace.sqlite packet.json --pin PACKET_SHA256 --receipt-pin SUBMISSION_RECEIPT_SHA256 > results.json

Pin the exact original submission receipt bytes independently. The export
binds the original packet hash, the receipt hash, each registered model
manifest, input and result hash, row count and original model version.
The command opens an existing database in read-only mode, uses a single
consistent read transaction, and reruns each bounded native model against
the original packet inputs before returning any bytes. An incomplete
group or a changed receipt/result returns a nonzero exit status and no
JSON. Repeated exports of the same committed results are byte-identical,
including after later model promotions. Redirect through a new temporary
file and rename only on exit zero if an existing file must be preserved.

The native end-to-end qualification includes five batches and 4,213 real
held-out rows across the two already-approved formats. Two concurrent
exports match exactly; the database remains byte-identical. A modified
result with a recomputed local result hash is rejected by native replay.
Wrong packet/receipt hashes and incomplete batches produce no output.
The receipt pin is an external trust input, not a signature or guarantee
against an attacker controlling every input. This is an offline local
scoring workflow, with no managed service or network deployment.

    python -B -m unittest -v test_group_export test_group_submit test_group_promote test_receipt_status test_group_receipt test_group_rollback test_guarded_rollback test_impact
