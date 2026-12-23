# LocalBatch combined reviewed promotion and first batch admission
SW-09-07 | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

The model operator can bind an independently reviewed compatibility
promotion to its first new batch group, eliminating the gap between the
local version switch and job admission. Create the normal reviewed
promotion and an approved new group packet covering every tested model.
Review an additional JSON record of schema stackweft.promote-admit.v1
with promotion_approval_sha256 and new_packet_sha256.

    python -B promote_admit.py workspace.sqlite before.json after.json policy.json plan.json promotion.json new.json combined.json --pin APPROVED_SHA256

Compatibility replay, planned version changes, new job admission and
receipt are committed in a single transaction; a fault during a new
job insertion rolls back the promotion too. The receipt confirms
exact model pins, can be recovered on retries, and supplies the normal
group-run input receipt pin. A separately completed promotion or group
admission cannot be mislabeled as a combined operation. The native
test executes five first-admitted jobs and 4,213 rows at the promoted
versions, and exercises an injected failure and concurrent receipt
recovery. Offline local native adapters only.
