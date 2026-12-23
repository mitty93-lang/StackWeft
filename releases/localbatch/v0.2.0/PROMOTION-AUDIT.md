# LocalBatch historical promotion audit (SW-09-07)
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
LicenseRef-NULLIFY-Attribution-1.0; preserve all prior component notices.

A completed local deployment can be reviewed after active versions change.
The operator retains the two comparison packets, compatibility policy,
reviewed plan and approval, first batch packet, combined admission and
execution approvals, plus their trusted execution receipt digest.

    python -B promotion_audit.py workspace.sqlite before.json after.json policy.json plan.json approval.json new.json combined.json execute.json --pin APPROVAL_SHA256 --receipt-pin EXECUTION_RECEIPT_SHA256

The tool opens an existing database read-only and checks the exact historical
promotion event, approval chain, all stored receipts, fresh recomputation
of the approved output-change comparison, and native replay of the first
completed batch. It reports the reviewed switch, per-model comparison,
first batch receipts, aggregate rows and export digest. It avoids changing
the active version and emits no raw row results. A later legitimate
promotion leaves earlier evidence auditable. Wrong external digest or
changed historical switch event returns nonzero.

    python -B -m unittest -v test_promotion_audit test_group_export

Two native integration tests passed. The two comparison groups contain
4,213 input rows each; the complete first group also contains 4,213 rows
in five jobs. Exact replay remained valid after active versions changed;
the database bytes were unchanged by the read-only audit. The tests
also reject wrong trusted receipt digest and altered historical event.
These are fixture-backed local model deployments, not managed serving
or identity/authentication certification. Independent release review
remains pending; this is the tested private checkpoint.
