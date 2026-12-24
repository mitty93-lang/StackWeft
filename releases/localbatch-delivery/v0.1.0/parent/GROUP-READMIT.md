# LocalBatch explicitly reviewed group readmission
SW-09-07 | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

An operator with queued native jobs may want a comparison run under a
new active model version while preserving the original pinned queue.
Readmission creates a new group from the exact original approved input
packet. No existing jobs or model switches are changed. Review an
approval JSON of schema stackweft.readmit.v1 with source_packet_sha256,
source_receipt_sha256 and ordered targets: old_job, new_job, version,
model_pin, switch_event. Every target must be a different current
registered version. Supply the independent approval digest:

    python -B group_readmit.py workspace.sqlite original.json approval.json --pin APPROVED_SHA256

The result includes the new packet and new submission receipt pins for
the existing group-run command. Current version/event checks, admission
and the receipt are committed atomically. The original jobs must still
be queued on initial readmission; repeat approved calls recover the exact
receipt. The native test preserves five original jobs and creates five
new ones, runs both groups for 4,213 rows each and verifies their
different pinned models, concurrent replay, stale switch rejection and
a simulated insert failure. This is a local deployment comparison
workflow, not automatic migration or external deployment.
