# StackWeft ReadingGuide Studio v0.1.0
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

A local classroom reading-guide editor and handoff tool for fictional, teacher-authored notes. It turns a revision-preserving ShelfThread reading notebook into ordered lesson materials, with a question next to each selected reading and exact source replay for the final portable package.

## Intended users and purpose
Instructors, workshop facilitators and curriculum designers preparing synthetic classroom examples can curate notes, choose their order, add discussion questions, revise a guide and hand a Markdown reader to participants. The operator is responsible for selecting material they have permission to use. Use fictional educational examples only; do not put student identities, assessment records, confidential information or information about real people into the sample workflow. This is the independent local implementation of a document-authoring workflow in StackWeft catalog SW-16-03 (Document authoring). It is not an AI model, hosted classroom service or general enterprise document-authoring suite.

## Features
* Native ShelfThread note creation, tag search, revision history, guarded edit, restore and explicit export through the unchanged original native notebook implementation.
* Curated classroom reader containing exactly the selected notes, teacher-provided headings and discussion questions, in the intended order. Local source note revision fingerprints stay visible to the reader.
* Durable versioned guide drafts. An operator supplies the expected current version; older guide versions remain separately exportable and identical material cannot be saved as an immediate duplicate. To restore a prior edition, submit its original independent note export and plan against the latest version.
* Portable deterministic ZIP with a readable Markdown guide, machine-readable review material and a digest manifest. Exact verification regenerates the archive from independently retained native notes and plan.
* Local-only operation, standard library, no credentials, network calls, trained model weights, inference, publishing destination, student profiles or automated evaluation.

## Architecture
`native/notebook.py` and `native/shelfthread.py` are exact source files from ShelfThread v0.2.0; the notebook workflow uses the original content normalization and record digest. The wrapper validates that each selected note matches the original native digest and native canonical representation. The plan is separately validated; section IDs cannot repeat. Only selected canonical note records are placed into the guide's material. A small SQLite workspace stores ordered revisions plus a committed count and checksum, verifies the committed rows before every transaction, and rejects mismatches. This detects accidentally edited or dropped records, not intentional full database replacement or a malicious actor who controls every file. Independent retained records and packet files provide continuity outside a workspace. Export rebuilds exactly from the stored revision. Offline verification uses original external sources independently, never trusting a self-asserted manifest.

## Installation
Extract the archive into a writable local folder. Python 3.11+ with SQLite from the standard library is required. No pip installation or service account. Use a terminal in the extracted folder. Windows users can substitute `py -3` for `python`. A Markdown reader is optional; plain text works.

## Executable quickstart
Run the original local note creation and selected-note export with the supplied fictional fixture, then make a classroom reader:
```
python -B examples/make_notes.py workshop-notes
python -B guide.py init workshop.sqlite
python -B guide.py draft workshop.sqlite workshop workshop-notes/notes.json examples/plan.json --expected 0
python -B guide.py inspect workshop.sqlite workshop 1
python -B guide.py export workshop.sqlite workshop 1 workshop-v1.zip
python -B guide.py verify workshop-v1.zip workshop-notes/notes.json examples/plan.json workshop 1
```
The first draft prints version 1 and two sections. The ZIP contains three files: guide.md, review.json and manifest.json. Open guide.md in a Markdown viewer or text editor. It shows “Observe patterns” first and “Compare observations” second; the unselected example note is absent. The verifier prints `verified: true`, two sections and the packet's SHA-256.

## Full operating workflow
1. Make fictional reading notes. Use the native original notebook command: `python -B native/notebook.py save my-notes.sqlite cloud "Cloud sketches" --note-file cloud.txt --tag nature`. Save a locally authored plain UTF-8 text file first. To review history, `python -B native/notebook.py history my-notes.sqlite cloud`. To edit, pass the displayed current entry rev to `--expected` and history head digest to `--expected-event`. Use `native/notebook.py --help` for diff and restore.
2. Export explicitly selected reading notes via `python -B native/notebook.py export my-notes.sqlite selected.json cloud`. Retain this exact file with the original notebook; it is an independent source for later packet replay.
3. Write a plan (UTF-8 JSON) with a title and ordered section list. Every section contains `note` (native selected note ID), `heading` (teacher label), and `question` (teacher wording). Example:
```json
{"title":"Observation class","sections":[{"note":"cloud","heading":"Observation","question":"What cloud patterns did the fictional student notice?"}]}
```
4. Initialize one new workspace, draft the guide and inspect its material. Correct headings or questions in a separately saved plan and draft against latest version (`--expected 1` for revision two). Keep an exact copy of each plan and corresponding notes export.
5. Export the selected guide revision to a new ZIP. Review the Markdown and accompanying source note IDs. Share only manually after you have inspected the files; the software never transmits anything. The review JSON includes the selected note text and tags as well as the questions. It is not a redaction product: the raw input SHA-256 covers the source file, but the ZIP does not include unselected notes or the original raw notes export.
6. Use exact verification with saved independent sources and known guide/version. A changed source, changed packet, wrong version or wrong guide ID fails. This verifies that the specified edition matches the supplied source inputs, not that an arbitrary external source is true or suitable. It does not independently establish the history of a version. The workspace retains the local revision chain.
7. Recover a prior edition by exporting the stored revision or, if you want it to become the newest, submit its prior original sources against the latest revision. Save as a fresh output path.

## Commands and configuration
- `guide.py init DB`: creates a new mode-0600 SQLite workspace on POSIX; fails if path is occupied.
- `guide.py draft DB GUIDE NOTES PLAN --expected N`: validates exact native export schema and source note digests; N is 0 for a new guide, otherwise current guide version. Outputs guide, new version, section count and raw input hashes.
- `guide.py inspect DB GUIDE VERSION`: review a saved version including selected note texts.
- `guide.py export DB GUIDE VERSION OUTPUT`: atomically writes a new archive, never overwrites a file.
- `guide.py verify PACKET NOTES PLAN GUIDE VERSION`: exact deterministic replay without access to the workspace.
- `native/notebook.py`: local original source note editor, history, diff, restore and export. `native/shelfthread.py find DB QUERY --tag TAG` retrieves original notes. No model weights or inference data are supplied, so model commands are outside this product.

All inputs are explicit local paths. IDs are lowercase letters/digits/hyphens, begin with a letter and have at most 40 characters. Titles and headings are single line, at most 120 characters for guide and headings; note title up to 300. Notes at most 12,000 characters. Questions up to 1,000 characters. Native selected note file limit 100 notes and 2 MB; plan up to 30 nonrepeating sections, 2 MB. One workspace max 200 saved guide revisions. Outputs are strict UTF-8 JSON, Markdown literal text and deterministic ZIP. No browser, external runtime or remote configuration.

## Storage and recovery
Keep the native note database, exact selected export(s), plan(s), guide workspace and final ZIPs in a private local directory. Stop active use before backing up the SQLite workspace; a consistent SQLite backup or filesystem copy when closed can be restored under a different filename. Do not manually modify SQLite records or the seal. The local committed count/digest catches deletion or corruption on the next operation, but cannot protect a workspace against a deliberate whole-file rewrite. Restore a known good backup rather than resetting a failed seal. Old guide revisions and source hashes persist; deliberate removal should be performed by removing an entire closed disposable workspace after verifying backups. Export uses an atomic hard link within the destination filesystem, which must support hardlinks.

## Troubleshooting
A held stale version means another revision already exists; inspect the known current version and rerun only with intended source content. An unchanged-material response means the selected guide has no content change; use its existing version. An unknown note means the plan refers to a note outside the explicit export. A native digest mismatch signals corruption or unofficial edits; regenerate from the original notebook. An existing output failure is solved by choosing a fresh destination. Exact replay requires the original bytes of both source files, not a reformatted copy. If a database is held, keep it intact and restore a trusted backup. No automated recovery silently changes records.

## Reproducible qualification
Run:
```
python -B -m unittest -v test_guide
cd native
python -B -m unittest -v test_notebook test_shelfthread.TestShelfThread.test_save_then_tag_search test_shelfthread.TestShelfThread.test_revision_reconciliation test_shelfthread.TestShelfThread.test_idempotent_save test_shelfthread.TestShelfThread.test_tampered_note test_shelfthread.TestShelfThread.test_bad_identifier test_shelfthread.TestShelfThread.test_bad_tag test_shelfthread.TestShelfThread.test_empty_query test_shelfthread.TestShelfThread.test_unicode_title
cd ..
sha256sum -c SHA256SUMS
python -B package.py ../ReadingGuide-rebuild.zip
```
Seven integrated tests cover complete real CLI flow, retained editions, selected-only output, byte replay, malformed notes/plan, stale/duplicate guard, deletion seal and Markdown literal escaping. Eleven unchanged native notebook/note-only tests are included in the supported test command. The bundled original native test file also contains model-specific tests intentionally outside this release; no weights, data or model execution is distributed. The package is deterministic, manifest-whitelisted, sorted with fixed ZIP timestamps. Compare the emitted archive SHA-256 to its release receipt.

## Version, lineage and license
v0.1.0 is a separate first-party product, not a rewrite of the original ShelfThread release. Exact parent package digest and original files are described in PROVENANCE.md. Historical MIT license and notices remain intact under native/. New first-party material is licensed under LICENSE-SYNTHICSOFT-ATTRIBUTION (LicenseRef-NULLIFY-Attribution-1.0). The new examples are fictional and contain no original dataset records or quoted copyrighted books. Attribution must remain prominent. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. https://github.com/mitty93-lang/NULLIFY.
