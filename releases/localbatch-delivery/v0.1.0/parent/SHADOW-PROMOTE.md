# LocalBatch reviewed shadow promotion (SW-09-07)
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
LicenseRef-NULLIFY-Attribution-1.0; preserve vendor notices.

Operators can approve inactive native candidate output comparisons
without having temporarily promoted the candidate. The explicit approval
has schema stackweft.shadow-promotion.v1 with policy_sha256, shadow_sha256,
and plan_sha256. These SHA-256 pins cover the complete reviewed shadow
policy, generated shadow result and exact promotion plan, respectively.

    python -B shadow_promote.py workspace.sqlite before.json shadow-policy.json promotion-plan.json approval.json --pin APPROVAL_SHA256

Recompute shadow results and compare them to the approved digest within
one SQLite write transaction; validate the candidate versions and exact
historical active plan. Both model switches and the receipt commit together.
Reject missing, changed, stale or held evidence. Previously committed
approval can return the matching historic receipt without reapplying.

    python -B -m unittest -v test_shadow_promote test_shadow_compare test_group_compat

Three native integration tests passed, including the 4,213-row shadow
comparison, injected second-model switch failure that rolled back both
switches, exact idempotent concurrent receipt, and wrong approval pin.
This is local fixture qualification only; no managed serving or identity
certification. Independent release review remains pending.
