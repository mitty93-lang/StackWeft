# StackWeft LocalBatch durable group rollback receipt
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

When a coordinated rollback commits but the calling process loses its
response, rerunning the same approved plan should return the original
receipt without applying a second rollback. This opt-in CLI stores the
plan, its digest, the exact result and result digest in a dedicated
registry table inside the same SQLite transaction as all model switches
and switch events. The old group rollback command remains available.

    python -B group_receipt.py workspace.sqlite inspect sparseloom weightvault > group.json
    python -B group_receipt.py workspace.sqlite apply group.json --pin APPROVED_PLAN_SHA256

The same pinned plan retrieves its historical committed result, even
after later authorized model changes. It never claims those versions are
still currently active. Check the registry inventory for current state.
An absent receipt requires a still-current plan. Wrong digest, forged
receipt shape or corrupt receipt/event binding fails without applying a
new switch. This is local consistency handling rather than adversarial
database authentication; independently protect the registry.

    python -B -m unittest -v test_group_receipt test_group_rollback test_guarded_rollback test_impact

Actual native two-format five-batch workflow: all 4,213 real held-out
rows restored and independently matched. First successful CLI output
discarded, two fresh process retries return byte-identical receipt and no
additional switch events, later promotion remains unchanged when replaying
the old receipt. An actual SQLite receipt-insertion fault rolls back all
switches and their events; the next attempt recovers. Wrong plan digest
and a corrupted receipt digest are rejected. Prior group transaction
rollback and single guard checks remain intact.

Exact 664,547-byte prior group-rollback package SHA256
84da025a07d34493dfe23eee12e5a4a8919adde678571675e4b74a12dab75666
embedded unchanged. Private SW-09-07 candidate pending independent
preventative review; no new model or remote service.
