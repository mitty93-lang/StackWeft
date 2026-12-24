# LocalBatch reviewed promotion restore
SW-09-07 | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Restore the prior registered native versions from an exact compatibility-bound
promotion. Supply the reviewed approval record with schema
stackweft.reviewed-restore.v1, promotion_approval_sha256, and
promotion_receipt_sha256, and independently pin its bytes.

    python -B gated_restore.py workspace.sqlite restore.json --pin APPROVED_SHA256
    python -B -m unittest -v test_gated_restore

The promotion receipt, original promotion plan and recorded switch events
must agree; every current active/prior pair, version pin and latest switch
event must still match the reviewed promotion. A later switch therefore
cannot accidentally be undone. Both restore events and their receipt
commit atomically. A repeated exact approval returns the historical
receipt after validating it against the recorded events. A wrong approval
pin and failure of the second switch do not produce a partial restore.
This is an offline local deployment recovery workflow for approved native
data-only adapters. Compatibility measurements do not establish model quality.
