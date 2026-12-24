# StackWeft LocalBatch — atomic reviewed multi-model rollback
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Operators may need two or more related deployed local models to move back
together. A group plan records each active and previous version's immutable
manifest pins and exact switch event. The apply command reviews all members
within one SQLite transaction, then commits every switch event together.
One stale member or a mid-transaction database error leaves all switches
unchanged. The next newly submitted jobs use the restored version; jobs
already submitted retain their pinned version and prior output history.

    python -B group_rollback.py workspace.sqlite inspect sparseloom weightvault > group.json
    python -B group_rollback.py workspace.sqlite apply group.json --pin APPROVED_PLAN_SHA256

Independently review and pin the group plan. Two to 32 unique model names;
fresh plan required after a switch. This explicit local operator workflow
does not grant authentication, connect to hosted services, or execute
untrusted model code.

    python -B -m unittest -v test_group_rollback test_guarded_rollback test_impact

Actual native CLI comparison and immutable result hashes: all 4,213 original
held-out inputs, five batches, two supported data-only formats. Two
concurrent group attempts: exactly one commits. A stale member prevents
both switches; an injected SQLite failure on the second update rolls back
the first update and its event, leaving registry inventory unchanged.
Wrong plan digest, duplicate names and replay reject; queued comparison
jobs retain their version. The earlier single-model guard and paired
impact tests are retained. See GROUP-RESULT.json and GROUP-TESTS.txt.

Previous atomic single-model rollback package preserved exactly, 331558 B
SHA256 e47b667bebf5ba80965b20d8162177962a83a6efb603c242f50fa75fc22f3ee7.
This private candidate extends SW-09-07 with coordinated registry rollback
rather than another model or managed deployment. No public release until
the separate matching review is complete.
