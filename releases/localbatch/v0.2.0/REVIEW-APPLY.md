# LocalBatch exact review-bundle promotion (SW-09-07)
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
LicenseRef-NULLIFY-Attribution-1.0; preserve component notices.

The native shadow review ZIP can now be consumed directly, without
manually extracting its files. The reviewer independently authorizes
the exact policy, result and promotion-plan digests using the existing
shadow-promotion approval schema. The operator supplies both the review
ZIP hash and the separate approval hash.

    python -B shadow_review_apply.py workspace.sqlite before.json review.zip approval.json --review-pin REVIEW_SHA256 --approval-pin APPROVAL_SHA256

Validate the complete bounded ZIP, report, shadow evidence and plan
against both trusted digests before opening the registry. Hold or
modified evidence rejects. Then the previous native shadow promotion
replays the approved comparison under transaction, verifies the active
event/version history, and commits both switches and a receipt atomically.

    python -B -m unittest -v test_shadow_review_apply test_shadow_review test_shadow_promote

Three native tests passed, with 4,213-row comparison, wrong review and
approval pins, held review, re-pinned changed plan, injected second-model
switch failure and concurrent identical receipt. Local deployment fixture
qualification, no managed service or independent reviewer claim.
