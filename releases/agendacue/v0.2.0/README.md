# AgendaCue Classroom Minutes Studio v0.2.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

**StackWeft · SW-16-02 Meeting assistants.** A local fictional classroom handoff workshop for explicitly written agenda questions and proposed responses. A facilitator inspects the exact source, records one explicit disposition per item, previews a selected reading copy, and exports and verifies the exact receipt-bound package. The result includes accepted proposals only and clearly marks open and parked questions; it excludes unselected proposal text. No model weights, transcript, audio, real meeting records, real participants, notifications, contact details, external operations or automatic semantic inference.

The original AgendaCue v0.1.0 is a preserved question-triage project using a separate selector. This independent standalone classroom edition follows its meeting-assistant workstream without redistributing or executing that prior model, corpus or source. It does not claim equivalent functionality. It is distinct from ReadingGuide Studio's selected reading-note/question authoring or DataCheck's CSV quality checks. This workshop focuses on explicit final agenda dispositions and a limited publication reading copy.

## Installation and complete runnable example

Python 3.10+ standard library. Extract source ZIP into a private writable folder. No installer, network, account, audio or dependencies.

    python -B studio.py review example.json
    python -B studio.py preview example.json example-decisions.json

The first command prints the complete declared review, including the source-byte SHA and review digest. The second prints the planned reading copy and its receipt. For the exact included example:

    python -B studio.py export example.json example-decisions.json minutes.zip --expected-receipt 91c83d4ec9988e4e2b6fc2929dd2e12e6a3d83e5ecaf75e374c36fec4e1aae38
    python -B studio.py verify example.json example-decisions.json minutes.zip --expected-receipt 91c83d4ec9988e4e2b6fc2929dd2e12e6a3d83e5ecaf75e374c36fec4e1aae38

Use py -3 on Windows if needed. Open reader.html from the extracted minutes ZIP. The fictional story circle has opening accepted (forest scene), closing parked, title open. The unselected mountain and garden proposals are excluded. Counts are accepted 1, open 1, parked 1. The supplied decision file is printed with the exact source/review pins; for new data use the actual review digests and exact proposal identifiers. Export does not share or publish any output automatically.

## Input formats

Source JSON object contains exactly schema, title, items. Schema agendacue.classroom.v1. Title 1–100 printable characters. Items list 1–24 entries; each has id, question, proposals. IDs begin with lowercase ASCII letter followed by 0–39 lowercase letters/digits/hyphens; unique item IDs. Question 1–240 printable characters. Proposals list 0–8; each has id (globally unique among proposals) and text (1–400 printable characters). Text is single-line, trimmed, printed exactly. Proposals may be empty. Inputs UTF-8 JSON; duplicate keys, nonfinite numbers, extra fields and control characters reject. Maximum 128 KiB each; regular local files only, no symlinks.

Example source literal (complete):

    {"schema":"agendacue.classroom.v1","title":"Toy agenda","items":[{"id":"opening","question":"Which fictional scene?","proposals":[{"id":"forest","text":"Choose the forest."}]}]}

Save as toy.json and run studio.py review toy.json. Copy source_sha256 and review_sha256 into a separate decisions JSON. Complete decision object shape:

    {"schema":"agendacue.decisions.v1","source_sha256":"COPY_ACTUAL_SOURCE_SHA","review_sha256":"COPY_ACTUAL_REVIEW_SHA","decisions":[{"item":"opening","disposition":"accepted","proposal":"forest"}]}

The uppercase digest placeholders must be replaced by the actual 64 lowercase hexadecimal digests printed by review. Decision array must contain exactly one entry for every declared item, no additional or duplicate IDs. Disposition accepted requires an existing proposal belonging to that exact item. Open and parked require proposal:null. Decision ordering is immaterial to agenda ordering; output follows source item order. Stale source or review digest, foreign proposal, omitted disposition or unsupported fields reject. A parked or open item is neither a declared accepted response nor inferred failure.

## Architecture and output

    immutable bytes supplied by the user -> strict fictional agenda validation
      -> exact local review and review SHA pin -> explicit human-authored decisions
      -> validate complete per-item disposition inventory and parent digests
      -> preview selected reading copy + receipt SHA
      -> explicitly receipt-bound export -> exact byte verification

Review JSON schema agendacue.review.v1; credit, exact source_sha256, title, items (all authored proposals), review_sha256 = SHA-256 of canonical review JSON before that digest is appended. This review is local author working data. Preview JSON schema agendacue.reading-copy.v1; credit, title, source_sha256, review_sha256, decisions_sha256 (exact raw decision file SHA), counts (accepted/open/parked integers), items (ordered item ID, question, disposition, selected proposal object or null), receipt_sha256 (SHA-256 of canonical preview before this digest is appended). Counts sum to declared item count. Selected proposal object has exact id and text; unselected proposal texts are excluded. All questions remain visible regardless of disposition. The final ZIP has minutes.json (preview), reader.html (static literal reading copy with HTML-escaped text) and SHA256SUMS (two payload digests). It intentionally does not contain raw source, raw decisions or full author review. Verification requires those independent exact input files and receipt.

## Command reference

    studio.py review SOURCE
    studio.py preview SOURCE DECISIONS
    studio.py export SOURCE DECISIONS ARCHIVE --expected-receipt SHA
    studio.py verify SOURCE DECISIONS ARCHIVE --expected-receipt SHA

Review and preview print canonical JSON. Export exclusively creates fresh archive, verify reconstructs exact bytes without extracting untrusted archives. Both require SHA from the current preview. Existing destinations reject, as do altered/symlink archives, invalid text, stale source or receipt and incorrect decisions. Success exits 0; rejection exits 2 with no JSON output. Open or parked dispositions do not make the command fail. Export/verify output archive_sha256, mode and receipt_sha256.

## Privacy, backups and compatibility

Use only invented classroom questions and proposals; never record actual people, proceedings or meetings in this exercise. Source and decisions remain user-held separately. A review contains all authored proposals; a reading copy contains accepted proposals and all questions only. This is deterministic selected-output scope, not proof that omitted content never existed or a general privacy guarantee. Keep exact original source, exact decision bytes, receipt, ZIP and source/runtime version in a private backup. Whitespace-only changes in either file alter byte pins and cannot verify an old export. Exact ZIP byte replay is qualified on same runtime/compression implementation; different compression implementations can produce different bytes. SHA256SUMS verifies the two payloads independently; digests are not signatures, identity or actual approval authentication. No outward action is performed.

## Tests, rights, lineage

    python -B -m unittest -v test_studio
    sha256sum -c SHA256SUMS
    python -B package.py NEW.zip

Five native tests include 64 independently enumerated explicit disposition combinations (all accepted proposal choices/open/parked), selected-only JSON/HTML exclusion, invalid or stale source/foreign proposal guards, HTML escaping, actual CLI preview pin/export/verify/overwrite/tamper controls. New standalone MIT, canonical attribution grant and historical prior rights retained. No predecessor model, weights or corpus included; see PROVENANCE.md.
