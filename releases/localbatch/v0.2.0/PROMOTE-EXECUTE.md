# LocalBatch reviewed promotion and first execution
SW-09-07 | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Complete the first pinned native inference group within the same
transaction as the reviewed promotion and admission. This extends
PROMOTE-ADMIT.md. The final independently reviewed approval JSON has
schema stackweft.promote-execute.v1 and combined_admission_sha256.

    python -B promote_execute.py workspace.sqlite before.json after.json policy.json plan.json promotion.json new.json combined.json execution-approval.json --pin APPROVED_SHA256

Compatibility validation, version change, job admission, native
scoring and durable receipt commit together. A native output commit
failure rolls back the entire operation. The five first jobs process
4,213 rows under the approved promoted versions; the standard
read-only native group export verifies the resulting rows independently.
Exact repeat requests return the existing receipt; a separately
completed admission cannot be relabeled as an atomic execution.
Only the tested local data-only adapters are in scope.
