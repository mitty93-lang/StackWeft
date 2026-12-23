# LocalBatch native shadow deployment review draft (SW-09-07)
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
LicenseRef-NULLIFY-Attribution-1.0; preserve component notices.

Prepare a coherent review packet from a pinned baseline group and
candidate policy under one read-only snapshot. The command recomputes
actual native output comparisons, captures the exact current version
and event-bound promotion plan, and produces the policy, result, plan
and review status in one deterministic ZIP. A held result remains
available for inspection. No approval file or active change is generated.

    python -B shadow_review.py workspace.sqlite before.json shadow-policy.json review.zip --pin POLICY_SHA256

The operator reviews the outputs and must construct and independently
authorize the approval document for the prior shadow_promote.py workflow.
The separately authorized promotion recomputes the result and plan
binding before committing switches.

    python -B -m unittest -v test_shadow_review test_shadow_promote test_shadow_compare

Three native integration tests passed; 4,213 rows matched the previously
independent native comparison and the exact reviewed switch plan.
Database bytes unchanged during ready and held review preparation,
wrong pin and existing destination rejected. The private package contains
data-only native model fixtures and an actual local workflow, no hosted
serving or identity proof. Independent release review pending.
