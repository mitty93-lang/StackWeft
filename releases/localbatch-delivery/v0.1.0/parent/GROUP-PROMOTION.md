# LocalBatch coordinated model promotion — SW-09-07
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

This local operator workflow promotes a set of already registered
versions together. An explicit JSON selection identifies two to 32
distinct model names and target versions. Inspect returns a plan pinned
to each current switch event and immutable model package digest.

    python -B group_promote.py workspace.sqlite inspect targets.json > plan.json
    python -B group_promote.py workspace.sqlite apply plan.json --pin APPROVED_PLAN_SHA256

targets.json is a list of {"name":"sparseloom","target":"comparison"}
objects, one for each required model. Each model must have a different
active version and a valid nonrevoked target with the same adapter.
Application validates the whole reviewed plan before any switch, commits
all events and switches together with a durable receipt, and returns the
same historical receipt for an exact repeated plan. A later switch is
not undone by replay. New jobs use the replacement version, while jobs
queued earlier preserve their existing version pins. This is a local
registry operation, not a remote service or model accuracy claim.

    python -B -m unittest -v test_group_promote test_receipt_status test_group_receipt test_group_rollback test_guarded_rollback test_impact

Actual two-format native test: all 4,213 subsequent held-out rows agree
with the target native CLI. Two earlier queued jobs remained pinned to
their original versions. Same-version ABA changes invalidate the
reviewed plan; a SQLite abort during the second model update leaves
both unchanged. Two concurrent retries return identical receipts and
create only two switch events total. Historical replay changes nothing;
wrong digest rejects. Original parent package retained exactly.
Private SW-09-07 checkpoint for independent maintenance review.
