# LocalBatch read-only native shadow scoring (SW-09-07)
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
LicenseRef-NULLIFY-Attribution-1.0; preserve vendor notices.

A deployment operator can now compare registered inactive candidates
against an already completed group on the same exact native inputs,
without temporarily promoting the candidate or committing any candidate
job. Supply an independently reviewed policy JSON with schema
stackweft.shadow-compare.v1, baseline_packet_sha256, baseline_receipt_sha256,
candidates (each exact model name mapped to version and model_pin), and
limits (the existing group compatibility thresholds).

    python -B shadow_compare.py workspace.sqlite before.json shadow-policy.json --pin APPROVED_POLICY_SHA256

The command opens a read-only snapshot, replays baseline results and
validates that the baseline is still active. It scores each pinned
inactive nonrevoked candidate using the existing native data-only adapter.
It reports exact comparison measures and ephemeral candidate result
digests without storing jobs or changing active versions. Exit 0 indicates
the specified tolerance passed, 1 a measured hold, 2 invalid evidence.

    python -B -m unittest -v test_shadow_compare test_group_compat test_group_run

Three integration tests passed. Shadow scoring covered 4,213 genuine
fixture rows in five jobs over the two existing native adapters.
Result hashes and per-model measures matched the later separately
committed comparison and native CLI checks. Wrong candidate pin,
strict tolerance and stale active baseline rejected. Database bytes
unchanged across shadow passes and failures. Tolerance pass is not
accuracy parity or promotion authority. Independent release review remains
pending; the checkpoint is private.
