# LocalBatch Delivery Desk v0.1.0 — StackWeft SW-09-07
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

## Purpose and intended users
This is a standalone, offline batch-result delivery and recovery workflow for a local LocalBatch operator. It consolidates the existing manual bulk-file scoring and source-aligned export steps into a single exact, portable result packet. The existing published LocalBatch v0.2.0 already completes the defined single-workstation offline serving scope, including native registration, group scoring, version impact, reviewed promotion and rollback, backups, restore and CSV/JSONL export. Delivery Desk adds the distinct missing operator-facing delivery step: plan a pinned batch against the existing registry, execute or recover the native group, then create/recreate one deterministic result deliverable with exact source and result provenance. It does not add a model, re-train any model, supply network serving, or claim managed/distributed serving parity.

The original StackWeft canonical category is SW-09-07 Model-serving infrastructure. Use this tool only for authorized local data and the exact, documented offline WeightVault F64 and SparseLoom JSON adapters included in the unchanged original software. No external model downloads, arbitrary executable model graphs, model extraction/recovery, network listeners, account, billing or communication are provided.

## Product capabilities
- Read-only preflight of the pinned bulk-file manifest, exact source file bytes, selected model version/pin and native input grammar; distinguishes ready, admitted and complete groups.
- Explicit run of the existing atomic native group admission/scoring on a known local workspace. Retains original pins, receipt and results even across later active-version changes.
- Read-only recovery and verification of an already completed group from its independent manifest, source data and committed workspace. Does not queue or run another unapproved group.
- Atomic no-overwrite delivery ZIP combining exact original dataset manifest, native output, nested source-aligned CSV/JSONL output, delivery receipt, checksums and readable summary. No input rows, model packages or unrelated jobs are included in a delivery.
- Recover after an interrupted file-export stage without duplicate native jobs or changing active model versions. Verify final bytes by independent native replay with the original source files and committed receipt.
- Uses only existing native fixed-format adapters and documented dataset grammar. Local, private, no external delivery automation.

## Architecture
The parent directory contains every exact entry of independently qualified published LocalBatch v0.2.0, including known original data-only demo models, numerical held-out features, original MIT and attribution licenses and native tests. delivery.py imports only the parent native modules, never any user-provided code. bulk_files.load validates the independent manifest and dataset bytes and constructs the exact native chunk packet; bulk_score.score performs the established atomic native workflow. Delivery then opens the workspace using the parent's read-only group_export connection with query_only, verifies the exact committed receipt and replays each original native result. The wrapper merges ordered chunk outputs using the same data-only fields and creates the established source-aligned nested result ZIP with bulk_result_bundle. Run must commit native work before the output is written; a failed export can leave committed jobs but cannot claim a completed delivery. Recover is read-only and reconstructs it from the exact original inputs and native evidence. No new persistent schema or database journaling is created by Delivery Desk. Exact file fingerprints and replay establish content consistency, not identity, signature, measured accuracy on new data, or authorization to distribute.

## Install and quickstart
Extract the candidate into a fresh local folder. Python 3.11+ with standard SQLite deserialize support is required; no packages, network or credentials. The destination filesystem must support hard links for atomic no-overwrite delivery. Open a terminal at the extracted root; use py -3 on Windows.

    python -B delivery.py --help
    python -B demo_setup.py delivery-demo
    python -c "import hashlib; print(hashlib.sha256(open('delivery-demo/manifest.json','rb').read()).hexdigest())"

Copy the printed hash from demo_setup or the independent manifest read above in place of MANIFEST_SHA256:

    python -B delivery.py plan delivery-demo/workspace.sqlite delivery-demo/datasets delivery-demo/manifest.json --pin MANIFEST_SHA256
    python -B delivery.py run delivery-demo/workspace.sqlite delivery-demo/datasets delivery-demo/manifest.json --pin MANIFEST_SHA256 delivery-demo/results.zip
    python -B delivery.py verify delivery-demo/workspace.sqlite delivery-demo/datasets delivery-demo/manifest.json --pin MANIFEST_SHA256 delivery-demo/results.zip
    python -B delivery.py recover delivery-demo/workspace.sqlite delivery-demo/datasets delivery-demo/manifest.json --pin MANIFEST_SHA256 delivery-demo/recovered.zip

The demo imports the already-published native model packages, not newly created weights. It registers the two published version pins and copies the five existing non-identifying numerical input batches. Plan reports five native jobs, ready, and per-dataset pins. Run reports 4,213 native rows, five datasets, original model versions, output and native receipt hashes. Verify independently reconstructs the exact delivery; recover emits the same bytes to a new filename without any registry/job change. Open README.md inside the outer ZIP and then aligned-results.zip for each dataset's ordered CSV and exact native JSONL. The original fixtures include 237 SparseLoom rows and 3,976 WeightVault carrier-feature rows. Their original model card and dataset rights remain in the parent's MODEL-REUSE.md and PROVENANCE.md.

## Full operator workflow
1. Create an isolated local workspace using parent/localbatch.py and register approved existing fixed-format model packages with independently known manifest hashes. Follow parent/REFERENCE.md. Promote the exact versions intended for this delivery using the existing reviewed workflow. Keep source files and independent manifest privately.
2. Prepare the strict parent BULK-FILES.md manifest. Its schema is stackweft.bulk-files.v1; batch is an existing simple native identifier; each inputs entry has model, version, model_pin and files. Each file record uses name, format (native-json or strict weightvault-csv) and SHA-256. Source names are local basename-only, no duplicate names. The manifest hash must be independently computed/approved before passing it as --pin.
3. Run plan. Review state, model versions/pins, files and exact row counts. Any changed input or incompatible native fields are held before native work. No model registration or queue mutation is performed.
4. Run the exact approved delivery. If it commits successfully but writing the final file fails, do not promote another version merely to retry. The existing original pins and native receipt remain in the workspace. Once the path issue is corrected, execute recover against the same source directory, manifest and independent pin. A group that was merely admitted or never completed cannot be recovered; use explicit run to complete its original reviewed native work.
5. Keep the result ZIP and reported SHA-256 with your own independent receipt. The packet intentionally contains outputs, dataset names and hashes, not source records or model files. Treat the result as private; this application does not send it to any recipient.
6. Verify using the original source files and pinned workspace (or an independently restored workspace from the parent's backup process). The entire ZIP must match regenerated native output bytes, including checksum list and nested aligned bundle. Renaming source files, changing manifest or result bytes, stale pin or changed output is rejected. A later active-version promotion does not alter existing delivery output.
7. If a different source dataset or model version is deliberately required, use a separately reviewed new manifest and native group rather than modifying an old delivered artifact.

## CLI reference
Commands share workspace, dataset directory, manifest file, and required --pin. Run/recover/verify also accept output/packet path.
- plan: read-only native preflight, reports ready/admitted/complete, supported models, datasets, original receipt pin if present.
- run: validates active versions for a fresh submission, uses parent native atomic scoring, read-only replays committed results, writes new outer ZIP.
- recover: requires a complete committed group; read-only replay and fresh output.
- verify: requires complete committed group and independently supplied original manifest/source files. Compares exact archive bytes, no workspace mutation.
Exit 0 for completed operation, exit 2 for held/malformed/changed input, missing completed group, unsupported workspace/model, invalid path, replay mismatch or failed delivery.

## Configuration, bounds and data storage
No configuration file or environment credential. The parent model and data grammar applies, including two to 32 bounded native chunks, one to 16 logical models, up to 32 files per model with no duplicate basename, original native JSON/strict UTF-8 CSV, and parent file/row limits. Source files must be regular local files and independently pinned. The result ZIP is bounded by 64 times the parent's LIMIT, nested result bounds remain unchanged. The workspace contains existing registry/model and job data; this extension does not add external destinations. The output is created with local 0600 mode on POSIX; archive members are marked private. Do not use real personal records or unrelated source files. Filenames may reveal local project details, so restrict sharing. The bundle manifest cannot prove recipient authorization or the identity of the original operator.

## Recovery and troubleshooting
Output exists: choose a new filename; no artifact is overwritten. Wrong manifest pin or file hash: use the exact previously reviewed source. Model active mismatch: inspect plan and use the exact authorized native version, never silently switch. Complete group absent: recover is read-only, run explicitly to admit or finish. Source data lost: use trusted retained input copies; the delivery intentionally does not contain source rows. If the local registry/receipt is corrupt or missing, use the parent's exact backup/restore method; do not repair hashes or write invented receipts. Keep independent originals, returned digest and a consistent database backup. Unexpected output/path failure after native scoring is precisely the intended recover workflow: fix only the destination, then recover and verify. Preserve old versions and outputs.

## Reproducible qualification
    python -B -m unittest -v test_delivery
    sha256sum -c SHA256SUMS
    python -B package.py ../LocalBatch-Delivery-Desk-rebuild.zip

Integrated tests use the actual original two model adapters and all 4,213 original held-out rows with independent native CLI comparisons; validate exact post-promotion read-only recovery, injected failure after group commit, changed data before mutation, stale active model, uncommitted recovery refusal, duplicate output, forged rechecksummed result, and actual CLI run/verify. The preserved parent independent publication receipt qualified 40 native tests. Its own regression tests are unchanged; run them from a disposable copy because some emit evidence files. No live inference performance, training, model quality or external serving claims. Package deterministic fixed order/time and exact source hash manifests.

## Rights, version and creator
v0.1.0 is a distinct LocalBatch delivery orchestration extension, not a new model or catalog entry. Parent v0.2.0 exact original MIT and data rights/first-party attribution remain intact. New first-party code uses the canonical Synthicsoft attribution license in full. See PROVENANCE.md. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Candidate for independent public-release review; no public or external write has occurred.
