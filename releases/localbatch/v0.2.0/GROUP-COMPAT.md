# LocalBatch reviewed group compatibility gate (SW-09-07)
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

After a candidate version has been registered and scored on the same
approved native inputs as its previous version, compare two completed
multi-model submissions using independently reviewed tolerance limits.
This is a native output-change gate, not a classifier accuracy score,
nor does it grant authority to promote a model.

The policy schema is stackweft.group-compatibility.v1. It contains before
and after objects with packet_sha256 and receipt_sha256, and limits keyed
by exact model name. For the classification adapter, supply
max_changed_fraction. For the numeric adapter, supply
max_changed_fraction, max_mean_abs_delta and max_abs_delta.
All tolerance values are exact decimal or rational strings. Review and
pin the entire policy file before invoking:

    python -B group_compat.py workspace.sqlite before.json after.json policy.json --policy-pin APPROVED_POLICY_SHA256

The command opens the database read-only, independently replays both
groups using the full approved packets, then checks that every paired
member has the same input digest, model name, data provenance and row
count, while using distinct registered versions. It emits per-model
tolerance checks, exact fractions, result provenance and pass or hold.
Exit 0 passes the specified tolerance, 1 is a measured hold, and 2 is
invalid or incomplete evidence. All exact outputs are replayed before
any result. No model registry or active version is modified.

The native fixture includes 237 SparseLoom rows with 10 class changes
(10/237) and 3,976 WeightVault rows with all numeric outputs changed
(mean absolute change 6476/71 and maximum 166). The example policy
allows at most 1/20 class changes, numeric changed fraction 1, mean
absolute difference 100 and maximum 170; these are illustrative
user-input tolerances, not general product requirements. The paired
native direct CLI oracle agrees; a stricter zero numeric delta limit
holds the candidate. Wrong pins and incomplete policies are rejected.

    python -B -m unittest -v test_group_compat test_group_run test_group_export test_group_submit test_group_promote test_receipt_status test_group_receipt test_group_rollback test_guarded_rollback test_impact
