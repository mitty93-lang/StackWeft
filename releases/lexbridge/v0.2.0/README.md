# StackWeft LexBridge Review Studio v0.2.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

**SW-16-05 — Language translation, catalog reference SWO-0482 Argos Translate offline translation (https://github.com/argosopentech/argos-translate).** LexBridge is a distinct local English-to-German interface-label translation-memory application, not a general machine translator. It retrieves previously human-authored candidate translations from the original frozen LexBridge memory; the reviewer can explicitly select a candidate, supply a human translation, or skip any label. This edition adds persistent projects, immutable pinned source revisions, durable per-label decision history, exact patch export, and reproducible verification. No new translation model, no network service, no automatic publication, no user tracking, and no arbitrary code execution. The reference offering is an offline translation market reference only, not a claim of Argos model or API parity.

## Setup and actual example

Use Python 3.10+ with standard-library SQLite; no external packages, API keys, web server or account. Unpack the source ZIP in a private writable folder. From the extracted directory:

    python -B -m unittest -v test_studio
    (cd legacy && python -B -m unittest -v)
    python demo.py demo-output

On Windows use py -3 and change into legacy/ before the original tests. The demo runs actual CLI subprocesses with a small fictional book application plus the original licensed source label. It creates a fresh SQLite library, source-pinned actions and two reviewed ZIPs. The first version explicitly chooses the original candidate for Settings… (Einstellungen, without ellipsis), supplies the fictional manual translation Notizbuch öffnen, and skips the made-up book title. The second edition changes the manual label to Close the notebook; the new version requires fresh explicit choices (Notizbuch schließen), while the first reviewed release remains independently reproducible. The original held-out human reference has an ellipsis, Einstellungen…; the retrieved candidate does not. The demonstration deliberately preserves that real difference rather than upgrading an exact normalized match into an automatic correctness claim.

Extract a report ZIP. translated.ftl contains only explicitly accepted labels, scoped to the supported plain Fluent subset. review.html includes the reviewed source/translation pairs and disposition; review.json contains the exact source values, candidate provenance, per-key decision history, frozen memory/weight fingerprints and receipt. These are local review materials, not anonymous outputs. The export also contains the original MPL corresponding source archive, provenance and rights notice so reused strings retain their existing terms.

## Command and action reference

All commands use `python studio.py DATABASE ACTION action.json`, except init. Exit 0 is success; exit 2 means invalid input, stale revision, invalid decision, incomplete review, wrong receipt, or output collision. Each successful action prints JSON.

- init: `python studio.py private.sqlite init`; creates a new private database and refuses overwrite.
- create: {"project":"BOOK"}. Unique opaque ID starting ASCII letter, 1–64 alphanumeric/underscore/hyphen characters.
- list: {}. Lists project identifiers and verified revision counts.
- ingest: {"project":"BOOK","source":"example.json","sha256":"EXACT_HASH","expected_revision":0}. Imports exact UTF-8 JSON source-label map, assigning revision 1. For later imports supply previous revision and exact pin of new bytes. Duplicate current source bytes reject; historic identical bytes may be recorded after another revision.
- show: {"project":"BOOK","revision":1}. Returns exact source messages, original candidate suggestions, review history, current decisions, completion state, global decision sequence for this revision, and receipt hash.
- choose: {"project":"BOOK","revision":1,"key":"fictional-manual","source":"Open the notebook","mode":"manual","choice":null,"translation":"Notizbuch öffnen","expected_sequence":0}. Explicitly records one review choice at current revision. All decisions increment the same revision-local sequence. For a candidate supply mode candidate, zero-based integer choice, and its exact displayed translation. For skip supply mode skip, null choice and null translation. Manual mode uses null choice and a supported plain human translation. Exact original English value is required; no auto-acceptance. Revisions to decisions append entries and preserve previous ones.
- export: {"project":"BOOK","revision":1,"expected_receipt_sha256":"COPY_FROM_SHOW","output":"review.zip"}. Every supported label needs an explicit decision and at least one approval. Creates fresh ZIP only, no overwrite. A completed all-skipped review is visible but creates no patch.
- verify: {"project":"BOOK","revision":1,"expected_receipt_sha256":"COPY_FROM_SHOW","archive":"review.zip"}. Recomputes and compares exact reviewed package bytes, not arbitrary archive extraction. Older immutable source revisions remain readable and their completed exports reproducible after another source version is added.

Calculate independent SHA-256: `python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('example.json').read_bytes()).hexdigest())"`. The executable demo creates each action object and invokes every relevant command in order. Do not use a new source hash or sequence to approve stale source text.

## Scope and architecture

    explicitly selected source-label JSON + pinned original memory
                    -> native retrieval and per-label suggestions
                    -> SQLite project, source revision and exact suggestion inventory
                    -> explicit human candidate/manual/skip decision
                    -> current review, exact history and receipt
                    -> native Fluent patch + manifest + corresponding licensed source
                    -> exact historical verification

The source input is an object mapping supported Fluent keys to English text. This studio takes the plain supported-label JSON subset only. The original extractor remains available separately for pre-existing .ftl files (`python legacy/lexbridge.py extract FILE.ftl`); unsupported variables, markup, multiline patterns and selects are excluded by that original extractor and require separate manual handling. Do not treat the patch as a complete replacement for the original Fluent document. The new app accepts at most 100 source labels per revision and 262,144 input bytes; keys must match the original supported base/attribute grammar, values must be single-line plain text, at most 350 characters, printed and stripped, with no braces or angle brackets. JSON duplicate keys and nonfinite constants reject. The output uses the exact original native patch implementation and validates its plain-label roundtrip before packaging.

The original model memory contains 1,903 normalized training pairs, with 945 held-out source messages from separate historical modules. The original selected filter displayed 355 rows, with the reference found among the top three on 223 of 945; unfiltered token overlap hit 225 rows. These results are frozen original retrieval statistics, not new evaluation or translation correctness. The studio uses the included read-only, exact file-pinned memory and weighting parameters and never retrains. Fuzzy and normalized-source matches are suggestions only.

SQLite projects store current revision head and ordered inventory digest; snapshots store exact source bytes, hash, recomputed native candidate suggestions, decision head and decision-history hash. Decisions record source key, English value, explicit mode and selected/manual translation. Every action re-evaluates stored candidate evidence and verifies project and decision inventory, sequence and content. Source and candidate history remain bound to the current revision; stale updates, missing latest snapshots or consumed decision sequences reject. The app requires a private trusted local database; exact hashes are consistency checks, not authenticated signatures or tamper-proof storage. A privileged actor able to rewrite all records and matching pins or restore an older entire database can defeat this local-only consistency check. Maintain separately controlled backup hashes where appropriate. No automatic schema migration or remote synchronization.

## Data, reports and rights

Review only non-sensitive, owner-controlled interface text. SQLite contains exact source and translation text, and exported review.json and review.html include them. This is not anonymization; do not share projects containing private data. Stop writers before copying a backup. The report package contains translated.ftl, review.json, review.html, NOTICE, original MPL-source-provenance.md, exact firefox-string-sources.zip and SHA256SUMS. Mozilla-authored reused strings retain MPL 2.0 and original authorship, including the exact corresponding source archive. User-authored text retains its rights. The patch includes notice comments; use it as reviewed supported labels rather than silently overwriting a full complex localization file.

New first-party studio work uses LicenseRef-NULLIFY-Attribution-1.0. Original native MIT software, MPL 2.0 source strings, weights and corpus notices are preserved, not relicensed. Canonical original ZIP: https://github.com/mitty93-lang/StackWeft/blob/5ffeafeb266e1166db440b74097badb81ed6bfc6/releases/lexbridge/StackWeft-lexbridge-v0.1.0.zip ; original SHA-256 8aa4b857b41c32547ab035b2103b6c757b3e72005f0e4f3449f2bd607eba40c2. Firefox source and localization commits are separately pinned in the original provenance and exact source archive. The legacy fetch_corpus tool is retained as original source, but no remote operation is used by this studio or its tests.

## Reproduction and troubleshooting

Ten integrated native tests and eleven unchanged original tests cover reference candidate match, full two-version manual/candidate/skip workflow, exact source and receipt checks, stale source/decision rejection, invalid candidate and unsupported syntax, duplicate JSON, deleted source and decision tails, incomplete review, all-skipped rejection and deterministic historical export. The executable demo covers actual CLI actions across both revisions. Static HTML is generated; browser graphical display is not separately qualified. If an action rejects, reopen show/list, check exact pins and current sequence, and use a fresh destination. Preserve the original input source and versioned package beside local backups.

Verify the exact source manifest via `sha256sum -c SHA256SUMS`; reproduce the approved source archive via `python package.py NEW.zip`. It reads only fixed manifest paths, never a workspace database or local review outputs. 
