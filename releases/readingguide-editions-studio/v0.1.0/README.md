# StackWeft ReadingGuide Editions Studio v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

SW-16-03 – Document authoring. A local authoring application for facilitators who already use ReadingGuide Studio and want independently verified participant and facilitator editions of a fictional reading guide. The participant edition contains the selected readings and discussion questions with blank response space. The separate facilitator edition contains explicit authored discussion points. It does not collect learner answers, assess students, create personal profiles, generate questions or infer teaching answers.

## Features and boundary

Original ReadingGuide creates a revision-pinned selected notebook guide; this separate application verifies its exact packet against independently retained native note export, plan, guide ID and version. It produces two local reading-copy roles with explicit preview and role-specific approval. Participant construction never reads facilitator material and explicitly rejects a facilitator-file argument. Facilitator construction requires a separate authored discussion file pinned to the original guide, each selected native note revision and exact question. No hidden or unselected original note included. No model, hosted account, external access or automatic transmission. Only use fictional non-sensitive educational input.

## Installation and executable example

Python 3.11+ standard library/SQLite, writable directory supporting hard links. Extract and run:

    python -B demo.py demo-run

The demo uses the exact native ShelfThread notebook creation, ReadingGuide workspace, draft and portable export/verify. It produces the original selected guide and independently approved participant.zip and facilitator.zip. Open reading.html from each ZIP locally. The participant edition contains Observe patterns, Compare observations, and response space; facilitator edition adds teacher-authored talking points. The unselected source note is absent from both. The files are separate: transfer only the participant ZIP if intending a participant handoff; nothing sends it automatically.

## User workflow

Retain your trustworthy ReadingGuide source export and plan separately and the exact accepted guide.zip SHA-256, guide ID and version. The demo directory is a complete source example. Edition input syntax:

    python -B editions.py preview participant GUIDE_ZIP GUIDE_SHA NOTES_JSON PLAN_JSON workshop 1
    python -B editions.py export participant GUIDE_ZIP GUIDE_SHA NOTES_JSON PLAN_JSON workshop 1 CONFIRMATION participant.zip
    python -B editions.py verify participant GUIDE_ZIP GUIDE_SHA NOTES_JSON PLAN_JSON workshop 1 participant.zip

Replace uppercase placeholders with real local paths, independently recorded SHA and returned preview confirmation. Preview writes nothing. Facilitator preview/export/verify use facilitator role and --facilitator-file KEY_JSON as an additional argument:

    python -B editions.py preview facilitator GUIDE_ZIP GUIDE_SHA NOTES_JSON PLAN_JSON workshop 1 --facilitator-file KEY_JSON
    python -B editions.py export facilitator GUIDE_ZIP GUIDE_SHA NOTES_JSON PLAN_JSON workshop 1 CONFIRMATION facilitator.zip --facilitator-file KEY_JSON
    python -B editions.py verify facilitator GUIDE_ZIP GUIDE_SHA NOTES_JSON PLAN_JSON workshop 1 facilitator.zip --facilitator-file KEY_JSON

Use a fresh destination each time. Review the correct role and chosen data before explicitly exporting. A participant verifier needs the authorized original source inputs but never the facilitator file.

## Data contract and architecture

Parent exact native guide validates its source notes and plan, reconstructs the canonical original archive and requires equality with supplied guide bytes and external guide SHA. Guide version exact integer 1–200; native guide ID and source constraints preserved. Original selected note order, title, text and exact question remain unchanged, with note revision and SHA-256 of question UTF-8 text.

Facilitator JSON exact keys guide_sha256 and sections; each item exact keys note_id, note_revision, question_sha256, discussion_points. Every selected note occurs once, no surplus or omitted entries. Each revision and question hash must match the original participant preview. Discussion points are explicitly authored single-line trimmed printable strings (1–8 per section, 1–1,000 characters each); no automatic answer generation. Bounds: source note/plan 2 MB each, guide packet 4 MB, facilitator file 300 KB. A complete example is generated as demo-run/facilitator.json. The order of authored key rows can differ; output follows original guide order. Changing any key bytes changes facilitator confirmation; participant selection and hash remain unchanged.

The edition JSON records exact role, parent and original source hash, title, ordered section reading and question, and original note/question provenance. Only facilitator edition records facilitator file SHA and teacher discussion points. The participant edition has no facilitator digest or text. Both packets contain exactly edition.json, reading.html and SHA256SUMS; generated HTML uses escaped literal text, no scripts, network resources or active links, with separate visible role headings and print-friendly style. Selected notes themselves may contain private information; operator must choose permitted fictional material and inspect before sharing. Preview confirmation hashes canonical edition JSON and binds exact source, version and role. Export refuses mismatch or existing paths; verify recomputes entire packet bytes, including archive structure/transport. Digest is integrity evidence, not author identity; keep trusted original inputs independently.

## Troubleshooting and reproducibility

Exit 0 on successful command, 2 for held invalid data, changed source, role mismatch, stale approval, wrong key/answer fields, inaccessible path or occupied destination. Correct key source binding using exact preview metadata; regenerate a new preview. Do not overwrite old editions. Use the original runtime compression library for byte-exact verification.

    sha256sum -c SHA256SUMS
    python -B -m unittest -v
    python -OB -m unittest -v
    python -OB package.py rebuild.zip

Tests exercise actual native note creation and versioned guide replay, literal selected order, separate role approval and absence of facilitator material, stale/omitted/duplicate/unknown key holds, altered parent plan/packet and symlink, literal escaped markup, role collision, independent participant verification after changing facilitator data, and strict deterministic packaging. No browser rendering claim, real user session, deployment or provider parity.

## Rights and provenance

Canonical attribution grant, source-selected exact ReadingGuide Studio v0.1.0 and its original ShelfThread rights notices and provenance are retained unchanged. See PROVENANCE.md and catalogue-row.json for exact original hashes and category. The original native code remains separate; this release adds a local user-facing document edition workflow, not an alternative hosted writing product.
