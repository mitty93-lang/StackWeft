# LocalBatch Recipient Workbench v0.1.0
StackWeft · SW-09-07 (offline model-serving infrastructure)

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

## Purpose
The original LocalBatch v0.2.0 application covers an independently qualified single-workstation native registry, batch scoring, version control and rollback. Delivery Desk v0.1.0 adds exact post-commit result delivery and recovery. Recipient Workbench addresses a different practical handoff: someone receives one delivery archive and its independently supplied SHA-256 but has no access to the scoring workstation, registry, models or original data. They can inspect exact per-source output rows, prepare a bounded explicit review selection, produce printable and machine-readable selected outputs, and independently verify a later copy. The recipient cannot score, change model versions, reproduce missing inputs, or issue an approval. This is not hosted or distributed model serving.

Intended users are authorized batch-result recipients and local review operators working with nonsensitive data. It is intentionally offline and dependency-free. Result values are predictions from the prior supplied packet, not observed labels, performance measurements, identities, or future forecasts.

## Features and architecture
- Independent recipient pin, strict ZIP member allowlists, regular-file and inflated size bounds, duplicate JSON/member rejection.
- Validate outer SHA256SUMS, delivery hashes, source manifest/model/version/pin bindings, native result hashes, every native source offset, exact nested CSV/JSONL bytes and full row coverage.
- Read-only summary and bounded source-relative rows with model-wide row ordinal and exact source/model provenance.
- Explicit selection sidecar with the recipient's reviewed, flagged, or deferred tags. No algorithm assigns a tag. Overlap, bad bounds, unknown source, stale packet, unsupported tags, and wrong independent selection pins hold.
- Deterministic source-ordered review bundle: accessible static HTML, CSV, JSONL, original selection JSON, receipt and SHA256SUMS. No original source rows, models, executable code, hidden private files or network functions in the output.
- Fresh no-overwrite atomic output. Verify reconstructs the expected bundle and compares exact bytes.

    Independently supplied Delivery Desk ZIP + SHA-256
                          |
           strict archive and cross-binding validation
              /                           \
   summary / scoped output view       explicit selection JSON
                                            |
                                verified selected row export
                                  HTML + CSV + JSONL + receipt
                                            |
                                  independent byte verification

The workbench is plain Python standard library; it never imports the earlier native execution modules. Parent software and datasets are separately supplied and remain unchanged. The qualification fixture was independently verified using the exact earlier native workbench and both previously published data-only model adapters.

## Installation
Extract this source ZIP into a fresh directory. Use Python 3.11+ on Linux, macOS, or Windows (replace `python` with `py -3` on Windows). No packages, service, listener, credentials, registry, source data or models are required. Verify source checksums with `python -B package.py --verify`; new output files require a filesystem that supports hard links. Do not use untrusted or sensitive production data unless you are its authorized local recipient.

## Reproduce the real example
Download the exact previous first-party [Delivery Desk v0.1.0](https://raw.githubusercontent.com/mitty93-lang/StackWeft/cc11d33954d5c3308f2bbd3dcc30c2fca14fb5ab/releases/localbatch-delivery/StackWeft-LocalBatch-Delivery-Desk-v0.1.0.zip), 248174 bytes SHA-256 `f4b375a76e3fb734993a3d4e124349ec8ec3f1b90a0e1b5c11fef7a3004bdca9`. Follow its documented demo setup and run to obtain the example result packet. Do not copy or distribute its model artifacts into this recipient package. Its independently reproduced demo packet SHA-256 is `9f07268551035b6aeb7fe980f6f79df7fc118f0876512d311c4909b60fc5c143`, 56561 bytes, manifest pin `5e464a09266b61b1173a80cb7f8d4e12cbadd4f2b89be6c915b59c9d101d3ea8`. Use these pins only for the exact demo files. For another delivery, independently obtain its original pin from the sender using an authorized channel. This product does not establish the identity or authorization of a sender.

Assuming `results.zip` is the exact previous demo result in the current folder:

    python -B workbench.py --help
    python -B workbench.py summary results.zip --pin 9f07268551035b6aeb7fe980f6f79df7fc118f0876512d311c4909b60fc5c143
    python -B workbench.py rows results.zip --pin 9f07268551035b6aeb7fe980f6f79df7fc118f0876512d311c4909b60fc5c143 weightvault-batch-4.json 975 976
    python -B workbench.py prepare results.zip --pin 9f07268551035b6aeb7fe980f6f79df7fc118f0876512d311c4909b60fc5c143 selection.json --pick sparseloom-batch.json:1:3:flagged --pick weightvault-batch-4.json:975:976:deferred

The overview contains five source datasets and 4213 native output rows. The actual prior model rows are 237 SparseLoom outputs plus 3976 WeightVault outputs; the sample final two rows are model ordinals 3975 and 3976, numerical output 83.0 each. That value is an original historical-reference model output, not a new prediction or a forecast. The tags in this demo are fictional review annotations chosen solely to demonstrate functionality.

Copy the `selection_sha256` from the prepare command as SELECTION_SHA256. Keep the sidecar independently with the delivery pin.

    python -B workbench.py export results.zip --pin 9f07268551035b6aeb7fe980f6f79df7fc118f0876512d311c4909b60fc5c143 selection.json --selection-pin SELECTION_SHA256 review.zip
    python -B workbench.py verify results.zip --pin 9f07268551035b6aeb7fe980f6f79df7fc118f0876512d311c4909b60fc5c143 selection.json --selection-pin SELECTION_SHA256 review.zip

Extract only your own verified review bundle and open `review.html` locally in an ordinary browser (no scripts, network, images or outside links). This HTML is intended for inspection/printing; the verification harness checks deterministic content, not real browser hardware or print output. The adjacent CSV provides simple row-based access; the JSONL contains exact structured result values. The receipt reports 5 selected rows, tags flagged=3, deferred=2, reviewed=0. Re-running export into a different fresh filename yields identical bytes.

## Workflow and command reference
Each command uses `packet --pin SHA256`.
- `summary`: outputs schema, verified SHA-256, total count and source descriptors with source SHA, row counts, model identifiers, version and manifest pin, nested CSV/JSONL hashes and starting model ordinal.
- `rows SOURCE FIRST LAST`: inclusive one-based range in one exact source name; at most 2000 rows per request. Returns source-relative and model-wide ordinal, independent source SHA, exact version/model pin and prediction.
- `prepare OUTPUT --pick SOURCE:FIRST:LAST:TAG [--pick ...]`: writes a new selection file, outputs its SHA-256 and selected count. Every tag is explicitly supplied, never inferred. Tags: reviewed (operator reviewed), flagged (needs attention), deferred (not yet addressed). They do not authorize action or assert correctness. Ranges must be nonoverlapping and within original source. Save a new sidecar for revisions.
- `export SELECTION --selection-pin SHA256 OUTPUT`: checks both independent pins and safely emits exact deterministic review bundle. No overwrite.
- `verify SELECTION --selection-pin SHA256 BUNDLE`: read-only exact recomposition. A successful receipt verifies the saved reviewed subset matches this exact delivery and selection, not independent model accuracy or actual human review.

Selection schema example:
    {"schema":"stackweft.recipient-selection.v1","delivery_sha256":"<64 lower hex>","items":[{"source_name":"sparseloom-batch.json","first":1,"last":3,"tag":"flagged"}]}

This sidecar is a data-only record, not executable code. Item order is normalized into source order for exports while the exact original selection bytes and pin remain in the review bundle. Use exact file names from overview, not paths or inferred labels.

CSV columns: source_name, source_sha256, source_row, model_row, model, version, model_pin, tag, result_json. The compact result JSON preserves the original structured prediction; classifier label text is never inserted as a formula. HTML escapes all content. Numeric and classifier results are not combined into a common metric.

## Persistence and privacy
The two independently pinned inputs are the only state. The workbench creates no database, model cache or background process. It never rewrites either input or generates an actual decision. Back up the original delivery and selection with their independently stored hashes; recover output by rerunning export to a fresh path. A review bundle is derived potentially sensitive data; keep it local unless independently authorized for sharing.

Maximum compressed and inflated packet bytes: 64,000,000. Maximum native rows: 100,000, 100 model/source groups, 2,000 selected rows. The exact supported schema is the prior v1 batch delivery/bulk result format with native classifier or historical-reference numeric output. Other or arbitrary model forms are rejected. No arbitrary code or graph loading.

## Troubleshooting
Exit 0 means the requested operation succeeded; exit 2 reports controlled validation or filesystem errors. Pin mismatch: recover the exact artifact and independent digest, never recalculate a replacement pin merely to bypass the hold. Unexpected member or source range: return to the original authorized sender for an exact delivery. Overlapping selections or bad row bounds: inspect overview/rows and prepare a new sidecar. A full/occupied output path: use a fresh destination; hard links unavailable: choose an eligible local volume, without changing prior evidence. Changes to input bytes require re-verification; a new digest alone cannot establish sender identity.

## Reproducible qualification
With the exact previous demo packet:

    python -B test_workbench.py results.zip --pin 9f07268551035b6aeb7fe980f6f79df7fc118f0876512d311c4909b60fc5c143

Seven integrated test cases exercise exact all-4213-row reference readback, full native CLI prepare/export/verify with two identical outputs, rehashed row and source-range substitution rejection even with new outer hashes, wrong external pins, duplicate/extra/unsafe archive cases, and invalid overlapping tags/ranges. The previous Delivery Desk native replay separately verified the same 4213 scoring rows against the immutable source manifest and existing native registered models. Receipt evidence is fixture-scoped. No claim of fresh prediction quality, production approval, arbitrary model support, hardware, cloud or managed serving parity.

## Versions, rights, and credit
This v0.1.0 is the first recipient-only workflow. Parent LocalBatch and Delivery Desk packages remain independently published and unchanged. New first-party work uses the exact LicenseRef-NULLIFY-Attribution-1.0 file. Parent MIT license and NOTICE/model reuse references remain exact for attribution; their historical statements refer to the original package, not this source-only release. No model weights, dataset inputs, original delivery archive, or actual derived dataset outputs are bundled here. Original benchmark data credits: Patrick Ciarelli and Elias Oliveira (CNAE-9), DOI 10.24432/C51G7P; Nassim Dehouche (Facebook Live Sellers in Thailand), DOI 10.24432/C5R60S, both UCI CC BY 4.0. See PROVENANCE.md for immutable canonical release identifiers.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
