# LocalBatch reviewed compatibility-bound atomic promotion
SW-09-07 | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

The local model operator has registered and tested two versions of each
model on matched native input groups. Use the group compatibility policy
with its exact approved SHA-256, run group_compat.py, and independently
review its resulting compatibility record. Inspect the real current
active versions, their switch events and candidate pins with
group_promote.py inspect. The separate approval JSON schema is
stackweft.gated-promotion.v1 with policy_sha256, compatibility_sha256 and
promotion_plan_sha256. Independently pin those exact approval bytes.

    python -B gated_promote.py workspace.sqlite before.json after.json policy.json promotion-plan.json approval.json --pin APPROVED_AUTHORIZATION_SHA256

The entry point replays both exact input groups and evaluates the
approved thresholds inside the same local writer transaction as the
conditional atomic switch. The tested before/after version pins must
match every planned active/target version exactly. A compatibility hold,
wrong hash, changed plan or stale switch history cannot partially
promote. Durable approval and promotion receipts commit together. An
identical subsequent request revalidates evidence and returns the
historical receipt, without performing a second switch. A promotion
already made outside the reviewed approval is not relabeled as one.

The native test uses five paired batches/4,213 rows across two supported
adapters. A tight bound holds the switch, a reviewed but untested
target is rejected, and an injected second switch fault preserves both
original active versions. Two simultaneous calls recover the one exact
receipt; independently scored new batches use exactly the candidate
versions after promotion. Earlier standalone group promotion and
group export remain compatible with their actual previous entry points.
The test is a local workflow on approved benign native model fixtures;
output-change tolerance is not accuracy or frontier-model qualification.

    python -B -m unittest -v test_gated_promote test_group_compat test_group_run test_group_export test_group_submit test_group_promote test_receipt_status test_group_receipt test_group_rollback test_guarded_rollback test_impact
