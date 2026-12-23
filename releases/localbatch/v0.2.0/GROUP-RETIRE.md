# LocalBatch reviewed inactive version retirement
SW-09-07 | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Review an explicit list of two to 32 model/version pairs before retiring
inactive registered versions. Retire means marking the version revoked
for future use; original model bytes and completed inference history
remain stored. Active versions, immediate rollback targets and versions
with queued jobs cannot be retired through this workflow.

    python -B group_retire.py workspace.sqlite inspect targets.json > plan.json
    python -B group_retire.py workspace.sqlite apply plan.json --pin APPROVED_PLAN_SHA256

The independently approved plan pins each version, active/previous state,
switch event and completed-job count. Compare the live state inside one
transaction; revoke all members or none, preserving the receipt for
retry. The native synthetic fixture has two models with three registered
version names each, including an alias for testing history. Retirement
of the old group preserves all 4,213 completed native outputs, leaves
both rollback targets functional and rejects active, previous and
queued dependencies. Injected second-write failure and simultaneous
receipt recovery are tested. No deletion or external registry changes.

    python -B -m unittest -v test_group_retire test_group_readmit
