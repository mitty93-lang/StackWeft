# ContextParcel Workbench v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. First-party local software with exact bundled attribution license and historical MIT terms.

## Purpose and intended users
Document reviewers, local research librarians and educational authors can assemble an exact selected set of whole authored document sections into a portable reading packet with an independently checkable evidence byte budget. Required sections reserve space before any optional selection; optional requests are processed in authored order, and missing or too-large optional references are visibly omitted. A missing or over-budget required section holds the entire packet. Source replacements invalidate previous selection and readiness. No model prompt submission, answering, generated text, live retrieval or service.

Actual StackWeft SW-11-06 Context assembly / Retrieval and enterprise knowledge; named market reference SWO-0027 Amazon Bedrock Knowledge Bases. This version is the bounded offline manual evidence-packing subset, not Bedrock, vector retrieval, hosted knowledge base, AI model or provider parity. All included documents are original fictional exercises.

## Installation and architecture
Python 3.10+ standard SQLite/JSON/ZIP. No dependencies, accounts, network, model or service. Extract in a private trusted directory; `python -B package.py --verify`; `python -B test_workbench.py` for actual native qualification.
```
Pinned authored multi-document source
       -> immutable SQLite source revision
       -> explicit document/section request list with required flags
       -> exact historical ContextParcel serialization budget
              | reserve all required sections first
              | admit optional whole sections in request order if they fit
              | record omissions or hold on missing required data
       -> explicit separate exact ready/hold review
       -> evidence.json, static reader.html, receipt and manifest
       -> byte-exact verification from retained DB/head
```
Historical ContextParcel v0.1.0 uses whole evidence records under a byte budget. Workbench uses its exact JSON serialization function only, extending to authored document/section references; no historical aggregate records, model weights, estimates or inference used. Each selected record contains exact authored section text, title/heading and document/section digests. SQLite write transactions compare an independently kept expected head and replay entire history, designed for moderate local workspaces.

## Quickstart: fictional paper/cards evidence
From clean extraction (POSIX shell):
```sh
DB=fictional.sqlite
python -B workbench.py --db "$DB" init fixtures/source-v1.json --pin 72b272f3646d08f9568c6a0e02389d39901ea15a2e06793590da2966e758df9d
HEAD=REPLACE_WITH_PRINTED_HEAD
python -B workbench.py --db "$DB" catalogue --head "$HEAD"
python -B workbench.py --db "$DB" draft fixtures/held.json --pin 925aa970f46e1dac4267bd4f65d691df7bde0aeb247aa9c145e73297a58e963b --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
DRAFT=REPLACE_WITH_DRAFT_SHA256
python -B workbench.py --db "$DB" status --head "$HEAD"
python -B workbench.py --db "$DB" review hold --draft-pin "$DRAFT" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B workbench.py --db "$DB" draft fixtures/ready.json --pin 2a054e3c7ebe404ed623c001090fe240714a2134edf6944ce964ae02591f5f50 --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
DRAFT=REPLACE_WITH_NEW_DRAFT_SHA256
python -B workbench.py --db "$DB" status --head "$HEAD"
python -B workbench.py --db "$DB" review ready --draft-pin "$DRAFT" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B workbench.py --db "$DB" export selected.zip --head "$HEAD"
python -B workbench.py --db "$DB" verify selected.zip --head "$HEAD"
```
First budget five bytes holds required evidence. Second budget exactly 1,160 bytes: paper:first, cards:hint, cards:last selected in requested order. Early large optional paper:extra is omitted for budget; absent optional cards:absent recorded. Two required sections remain reserved even though an optional request precedes them. Reader shows exact authored whole sections, no generated summary. No optional content silently fills missing required content. A complete draft still needs separate ready review.

Second source version:
```sh
python -B workbench.py --db "$DB" import fixtures/source-v2.json --pin 3da5078a88001f7cf251a561909b2a08e536699ec5ea9f3c157d5ed3e405fa87 --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B workbench.py --db "$DB" compare --head "$HEAD"
python -B workbench.py --db "$DB" draft fixtures/ready-v2.json --pin fa43337a4b77a3b1334e36577f41bd80b4cc3f9cd6268377c10105099f789a84 --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
DRAFT=REPLACE_WITH_NEW_DRAFT_SHA256
python -B workbench.py --db "$DB" review ready --draft-pin "$DRAFT" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B workbench.py --db "$DB" export second.zip --head "$HEAD"
```
Cards:last content changes, cards:hint section unchanged but enclosing document digest changes (citation-changed). Paper sections unchanged. Earlier plan and ready state invalidated; old packet requires retained historical pinned DB for verification.

## Input and configuration
Source is regular non-symlink UTF-8 JSON exactly schema/documents, schema contextparcel.workbench.v1; max 2 MB, 1–100 documents, 1–100 sections per document and max 1,000 sections total. Document fields exactly id/title/sections; section fields exactly id/heading/text. IDs lowercase ASCII letter-leading with letters, digits, underscore, hyphen max 64; unique document IDs and section IDs per document. Title/heading printable nonblank max 300, text max 12,000, newline/tab permitted. Example:
```json
{"schema":"contextparcel.workbench.v1","documents":[{"id":"paper","title":"An authored fictional document","sections":[{"id":"card","heading":"Illustration","text":"A paper square has four sides."}]}]}
```
Plan JSON exactly schema/source_sha256/budget_bytes/requests. Budget finite integer 4–2,000,000 (bool rejected), 1–500 unique requested document/section pairs, every request exact document/section/required boolean. Example:
```json
{"schema":"contextparcel.workbench.v1","source_sha256":"REPLACE_WITH_EXACT_DIGEST","budget_bytes":1500,"requests":[{"document":"paper","section":"card","required":true}]}
```
Budget covers exact UTF-8 bytes of the entire serialized evidence.json array, including punctuation, indentation, citation metadata and final newline. It does not cover packet ZIP, receipt/HTML or tokens. Required existing records first reserve their full array cost; if required missing or too large, nothing selected and no ready. Then optional present whole sections considered in request order and admitted if resulting evidence array fits. Output always uses original request order. Missing optional and budget reasons explicit; empty selection holds. Unrequested section count recorded; no unrequested text enters packet. Source replacement resets draft. Only exact source and plan bytes retained; no user data needed.

## Native CLI reference
All calls use `workbench.py --db PATH COMMAND`. Every non-init requires independently retained current `--head SHA256`.
- `init SOURCE --pin SHA256`: create absent workspace from exact source.
- `import SOURCE --pin SHA256 --head H`: add exact new document snapshot; prior draft/review reset.
- `catalogue --head H`: list current IDs/title/heading/citations omitting section text.
- `draft PLAN --pin SHA256 --head H`: exact request/budget plan, returns new draft/head; incomplete plan retained as findings.
- `status --head H`: bytes, required cost, selected IDs/citations, optional omissions, required findings, unrequested count, ready/hold state; no selected section text.
- `review ready|hold --draft-pin SHA256 --head H`: one explicit latest-draft decision, ready requires complete nonempty selection. This is a local operator state, not authenticated person or authority. New draft clears prior review.
- `compare --head H`: latest two source snapshots; sections added/removed/changed/citation-changed/unchanged.
- `export ABSENT_ZIP --head H`: complete explicitly ready packet, never overwrite.
- `verify ZIP --head H`: exact read-only packet replay.
Successful commands emit JSON/credit and exit 0. Invalid inputs, stale/mismatched pins, hold export, occupied/changed destination exit 2 stderr. A valid held draft is inspectable, not command failure.

## Output, persistence and private boundaries
evidence.json is exact budgeted whole record array; each record includes document/section/title/heading/text and canonical document+section SHA256. Citation digests identify authored objects, not legal provenance/identity. receipt.json binds source/plan/draft/head and exact evidence bytes/hash, selected references, omission/required findings and counts. reader.html escapes authored content as static preformatted text, no script or remote resource; can be viewed manually. SHA256SUMS covers these three payloads. Unselected content excluded; source hashes may identify document versions. Do not include actual user chat, secrets or private records; no automatic PII detection, anonymization, content filtering or encryption claimed.

SQLite retains full exact original source snapshots, request files and decisions; POSIX init requests 0600. Keep database and independently retained head protected. Back up only consistent DB with writers exited or through SQLite backup API. Chain replay detects edited/truncated history relative to independent pin, not an actor replacing both. No external authentication, migration or corruption repair. No actual service submission, network or publication.

## Troubleshooting
Wrong pin: verify intended untouched source against independently retained digest. Wrong head: recover latest successful command receipt rather than reset. Required missing: correct authored source or request and explicitly revise. Required budget exceeds limit: choose a new authored budget or selection, do not silently omit required sections. Optional omissions visible by reason. Wrong draft or stale source: status and submit new plan; readiness never carried forward. Occupied destination: fresh absent ZIP; if storage fails mid-write, abandon new incomplete file and verify fresh export. Corrupt ledger: restore known pinned backup, no automated repair.

## Qualification and lineage
Four fresh native subprocess tests cover held and exact ready budget/required reservation, optional missing and budget exclusion, seven independent literal JSON byte-boundary controls, original document/section citation digests, exact selected text, unselected sentinel absence, inert HTML escaping, source revision and stale plan/approval, required missing/duplicate/boolean/pin/extra field holds, concurrent stale writer and edited/truncated history, no overwrite and exact packet replay. No real documents, model quality, training, provider, browser or publication claim. Original ContextParcel v0.1.0 remains unchanged; this is distinct bounded local Workbench v0.1.0. See original licenses and PROVENANCE.md.
