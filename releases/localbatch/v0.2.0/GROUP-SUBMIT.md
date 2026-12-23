# LocalBatch atomic multi-model batch submission — SW-09-07
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

A request file with schema stackweft.group-submit.v1 has a jobs list
of 2 to 32 unique records, each containing job, model and input. Use the
actual native input object for that model adapter. The caller reviews the
entire packet and independently pins its SHA-256. The CLI validates
every input and current registered version inside one transaction
before creating any queued jobs. All jobs and a historical receipt
commit together.

    python -B group_submit.py workspace.sqlite packet.json --pin APPROVED_PACKET_SHA256

Exact packet replays return the original receipt, even when the
inference jobs have completed or an operator changes active versions.
The receipt binds each job's model, version, registered package digest,
input digest and row count. New requests colliding with an existing job
ID fail as a whole. The separately validated LocalBatch run command
processes the already queued jobs; each retains its original model
version. Submission is atomic, not simultaneous job execution.

    python -B -m unittest -v test_group_submit test_group_promote test_receipt_status test_group_receipt test_group_rollback test_guarded_rollback test_impact

The actual two native formats, five jobs and all 4,213 held-out rows
match direct native outputs. Wrong packet pin, invalid later member,
injected SQLite second-job failure and mixed new/existing job conflict
are rejected without partial insertion. Two concurrent identical
submissions have byte-identical receipt and just five queued jobs.
Replay after all jobs complete returns the same historical receipt.

Private local registry consistency checkpoint. Prior exact ZIPs remain
retained separately; this cumulative source tree omits redundant nested
ZIP copies. See LINEAGE.md for the immutable immediate predecessor.
