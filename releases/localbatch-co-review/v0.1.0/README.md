# StackWeft LocalBatch Co-Review Desk v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC · SW-09-07 Model-serving infrastructure (local passive recipient review)

## Purpose and users

A local operator-facing reconciliation application for two separately supplied, explicitly authored recipient-review selections of the same independently pinned Delivery Desk result archive. The prior Recipient Workbench supports one selection and one review export; this extension brings two together, describes agreement, conflicting tags, and one-sided coverage, allows explicit decisions for conflict rows, and creates a portable, source-bound reconciliation report. It does not score, re-run, rank models, estimate accuracy, change registry/defaults or issue model approval. It records supplied manual tags and compares their agreement only. Left/right are descriptive roles, not authenticated human identities; matching bytes do not establish independent authorship. Use authorized non-sensitive local fixtures or permitted outputs only.

## Installation

Python 3.11+ standard library. Extract to a fresh writable folder supporting hard links. No packages, environments, model files, service, listener, network or account required by this product. The model-free program uses the exact original passive Recipient Workbench validation module and original source/rights. Source tests require the independently obtained authorized native demo delivery archive, not weights or data. See PROVENANCE.md.

## Reproduce actual source fixture and quickstart

The original [Delivery Desk v0.1.0 release](https://github.com/mitty93-lang/StackWeft/blob/cc11d33954d5c3308f2bbd3dcc30c2fca14fb5ab/releases/localbatch-delivery/v0.1.0/README.md) already documents exact existing native fixture setup/run/verification. Use the independently permitted actual prior result archive with SHA-256 9f07268551035b6aeb7fe980f6f79df7fc118f0876512d311c4909b60fc5c143 (56,561 B). This is the fixed 4,213-row public demo output (237 SparseLoom plus 3,976 WeightVault source rows), not a new predicted dataset. The Co-Review source package includes no model artifacts or fixture results.

    python -B demo.py /trusted/path/results.zip demo-review

This invokes exact original Recipient Workbench prepare twice for two fictional tag sets, creates explicit comparison and generated demonstration resolution, exports co-review.zip and verifies exact bytes. Original two sidecars and resolution JSON remain separately available in demo-review/. The planned 8-row union contains 2 agreeing, 2 conflicting, 2 left-only and 2 right-only rows, and 4,205 unrelated rows are unselected. It makes one explicit right choice for a conflict, keeps the other held, and retains original tags. No model values or input records are included in new output. The demonstration is not actual human review.

## Operate on independently supplied local selections

Keep the complete original Delivery Desk archive and independent pin, and both explicit Recipient Workbench selection JSON files plus their separately recorded exact SHA-256 pins. Replace uppercase symbolic arguments with actual authorized local paths/pins:

    python -B coreview.py compare DELIVERY_ZIP DELIVERY_SHA LEFT_JSON LEFT_SHA RIGHT_JSON RIGHT_SHA

This is read-only, validates the original complete delivery and both selections against same exact source, prints comparison_sha256 and ordered row annotations. It preserves source name, SHA, source-relative row, model row, version and pin; no result values. The status per row is agreement, conflict_hold, left_only or right_only. Agreement means equal supplied tags, not approval. Left/right-only means no second tag.

Write resolution JSON with exact comparison_sha256 and decisions array. Each decision contains exactly source_name, source_row (positive integer), choice (left, right or hold). Include one explicit decision for every conflicting row; no unknown, surplus, duplicate or one-sided decisions. If no conflict, use empty list. Use hold to retain an unresolved conflict. The demo produces a complete sample. Original submitted tags and statuses remain intact regardless of choice; chosen conflict tag is null for hold or nonconflicts. No new tag inference or final approval is generated.

    python -B coreview.py preview DELIVERY_ZIP DELIVERY_SHA LEFT_JSON LEFT_SHA RIGHT_JSON RIGHT_SHA RESOLUTION_JSON
    python -B coreview.py export DELIVERY_ZIP DELIVERY_SHA LEFT_JSON LEFT_SHA RIGHT_JSON RIGHT_SHA RESOLUTION_JSON CONFIRMATION co-review.zip
    python -B coreview.py verify DELIVERY_ZIP DELIVERY_SHA LEFT_JSON LEFT_SHA RIGHT_JSON RIGHT_SHA RESOLUTION_JSON co-review.zip

Use actual exact confirmation from preview. Any altered delivery, sidecar or resolution bytes invalidate the preview. Export must use a fresh explicit path; verify regenerates all exact packet bytes. Keep independent originals/pins; hashes do not establish sender/reviewer identity or authority.

## Data contract, architecture and scope

Original passive workbench validates bounded regular ZIP members, manifest and complete native source-alignment. Selection format unchanged: stackweft.recipient-selection.v1, delivery_sha256, items; each item source_name, first, last (one-based inclusive source row), explicit tag reviewed/flagged/deferred. Original workbench enforces per-side bounds and overlap checks; combined union limit 2,000 selected rows. Distinct source rows are keyed by source name and row identity, not predicted value. Deterministic order is original delivery source group then row. Byte-level sidecar pins are mandatory. The comparison digest binds exact roles, pins, provenance and status. Resolution validates all conflict rows against comparison digest, preserves choices and both original tags, and reports selected union/unselected counts and remaining holds. Preview confirmation hashes canonical reconciliation data with resolution byte pin. No model result field or source input is written.

Output ZIP contains reconciliation.json, annotations.csv, review.html, SHA256SUMS; HTML is escaped static content with no scripts, remote links or outside resources. CSV and JSON are inert metadata only. The report may contain authorized source names and pins; inspect before manual sharing. This product sends nothing, creates no persistent registry or automatic approval. Exit 0 success; exit 2 for held malformed/pin/range/overlap/decision/role/transport errors and existing path. No browser/print/production device qualification. A compatible compression implementation is required for exact transport replay.

## Reproducible acceptance

Set the external fixture environment variable to the independently supplied exact demo delivery archive before running native tests:

    LOCALBATCH_DEMO_PACKET=/trusted/path/results.zip python -B -m unittest -v
    LOCALBATCH_DEMO_PACKET=/trusted/path/results.zip python -OB -m unittest -v
    sha256sum -c SHA256SUMS
    python -OB package.py rebuilt.zip

No fixture environment variable means qualification fails explicitly, not silently skips. Actual previous native Delivery Desk fixture regenerated and independently verified on the two existing approved data-only formats, 4,213 rows. Seven tests include independent literal row/model ordinal references spanning both formats, exact conflict/one-sided labels, explicit held choice, stale pins, overlap/boolean/malformed resolution, changed confirmation, reordered authored plan, equal-byte roles without approval, swapped sidecar roles, symlink, altered transport, fresh output and manifest omission/nonregular guards. Package source and rights are exact, no raw source rows, scorer, runtime, model artifacts or model scores distributed. See PROVENANCE.md and original unchanged parent rights.
