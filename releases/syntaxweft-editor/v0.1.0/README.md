# SyntaxWeft Editor v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. First-party local software with complete canonical attribution license and retained historical MIT terms.

## Purpose and intended users
Language-data editors, corpus curators and teaching-lab authors can take a pinned, authored CoNLL-U annotation exercise; inspect original SyntaxWeft structural issues; select exact existing word rows; propose explicit UPOS, HEAD and DEPREL field changes; compare successive drafts; record a separate readiness decision; and deliver a corrected local copy with an exact evidence receipt while the original remains untouched. The native structural gate detects supported shape/tree issues; it does not verify grammar correctness, generate model suggestions or assert that a curator is authenticated.

Actual StackWeft SW-04-05 Data quality validation, Data processing and stewardship. SWO-0440 Pandera dataframe validation is one named marketplace reference. This is a bounded corpus-annotation validation and controlled correction workflow, distinct from general tabular DataCheck Studio and original SyntaxWeft standalone audit; not a Pandera implementation, full UD validator, managed service or vendor parity. Includes original fictional six-word classroom corpus only, no real person material, private conversations or model data.

## Installation and architecture
Python 3.11+ recommended (standard SQLite, UTF-8, JSON, ZIP). No packages, server, accounts or network. Extract to private directory; run `python -B package.py --verify` and `python -B test_editor.py`.
```
Pinned original CoNLL-U bytes -> original SyntaxWeft structural audit
         -> exact line/token/old/new annotation fields selected by editor
         -> source-pinned patch -> immutable SQLite draft event
         -> candidate bytes (all other fields unchanged), native re-audit
         -> explicit ready/hold decision on draft pin
         -> corrected.conllu + receipt + static review HTML + manifest
         -> byte-exact verification against retained workspace/head
```
Original source audit and tag vocabulary are reused verbatim. Native historical tag model functions remain in the original source file, but this Editor uses only audit and TAGS; no weights, model execution, training or automatic rewriting. Full event history is replayed on each local action; moderate local documents only. SQLite transaction uses independent expected head to prevent competing stale edits from silently overwriting each other.

## Quickstart: fictional paper and card sentences
From extracted directory in terminal (POSIX example):
```sh
DB=fictional-corpus.sqlite
python -B editor.py --db "$DB" init fixtures/fictional.conllu --pin 28f92644eacd696890fedb04017fd02e1c8aef18870e42d3c37a0537ec899faf
# Copy exact head:
HEAD=REPLACE_WITH_PRINTED_HEAD
python -B editor.py --db "$DB" status --head "$HEAD"
python -B editor.py --db "$DB" locate 7 --head "$HEAD"
python -B editor.py --db "$DB" draft fixtures/partial.json --pin f579cf2295b4982442c8a92dbc7e62d2cd30b008375da11202f14ac3396e15cb --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
DRAFT=REPLACE_WITH_DRAFT_SHA256
python -B editor.py --db "$DB" status --head "$HEAD"
python -B editor.py --db "$DB" review hold --draft-pin "$DRAFT" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B editor.py --db "$DB" draft fixtures/complete.json --pin c56898286765c70cfccfe4064a3b90d7cd50d9db1b9a25bd7d10cea3782fd08d --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
DRAFT=REPLACE_WITH_NEW_DRAFT_SHA256
python -B editor.py --db "$DB" compare --head "$HEAD"
python -B editor.py --db "$DB" status --head "$HEAD"
python -B editor.py --db "$DB" review ready --draft-pin "$DRAFT" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B editor.py --db "$DB" export corrected.zip --head "$HEAD"
python -B editor.py --db "$DB" verify corrected.zip --head "$HEAD"
```
The original fixture comprises two fictional sentences, six regular word rows, and three findings: line 2 root relation mismatch; line 3 unknown UPOS; line 7 missing HEAD. The partial patch corrects the first two fields but leaves line 7 held. Ready and export are refused while a native issue remains. The complete patch makes all three specific author-selected corrections against the untouched original bytes and yields zero native audit findings. Separate ready review is still required. The original source file remains byte-identical.

## Source and patch schema
Source is a regular, non-symlink local UTF-8 CoNLL-U text file, maximum 2 MB, 10,000 split lines, 4,096 characters per line; LF only, no NUL. SyntaxWeft audits sentence boundaries, basic field count, IDs, multiword ranges, empty-node order/shape, UPOS, missing/invalid heads, root relations/count and cycles. Invalid source boundary, encoding or topology can be reported; this editor intentionally corrects only annotation fields of existing regular integer word lines. A source with other unresolved structural issues cannot become ready via an incomplete patch. Source examples must be authorized fictional non-sensitive text; no PII detection or anonymization is implied.

Patch JSON exactly schema/source_sha256/changes, with 1–5,000 entries. Each exact entry: line (1-based integer, not bool), token_id string matching existing regular positive integer word ID at that line, field one of UPOS/HEAD/DEPREL, before exact current original field, after explicit replacement. String lengths bounded 1–128, printable and no tabs. Each (line,field) can be selected once. No-op, mismatched source, token ID and original field rejection. Replacement UPOS must belong to original tag set; HEAD must be zero or positive integer identifier up to six digits; DEPREL must use lowercase ASCII letters with optional colon-separated lowercase subtypes. This is intentionally narrower than all possible corpus annotation formats. Existing forms, lemmas, XPOS, features, enhanced dependencies, metadata, token IDs, comments and line endings cannot be edited by this version. New text, automatic rule repair or complete UD syntax validation is not represented.

Example exact patch shape (use actual source hash, not placeholder):
```json
{"schema":"syntaxweft.editor.v1","source_sha256":"REPLACE_WITH_EXACT_64_HEX","changes":[{"line":7,"token_id":"1","field":"HEAD","before":"9","after":"2"}]}
```
Each draft always refers to original pinned source rather than stacking changes on a preceding draft. To revise, include all intended changes (not only the difference). Exact original patch bytes and candidate digest are retained. A patch creating a structurally invalid candidate can be preserved as an inspectable draft but cannot be ready or exported.

## Native CLI
All invocations use `editor.py --db PATH COMMAND`. Non-init operations require `--head SHA256` latest independently retained head.
- `init SOURCE --pin SHA256`: creates a previously absent DB, checks exact source, returns head.
- `status --head H`: source audit, exact source hash, latest draft's candidate hash/patch hash, explicit field changes, both native audits, readiness state.
- `locate LINE --head H`: shows this original regular word token ID/form and three editable fields. Comments, nonregular rows and invalid lines held.
- `draft PATCH --pin SHA256 --head H`: exact source-bound patch; returns new head and draft_sha256, clears prior review. Source never overwritten.
- `compare --head H`: adjacent drafts, added/removed/revised field edits with exact before/after patch entries and issue lists.
- `review ready|hold --draft-pin SHA256 --head H`: one explicit decision for latest exact draft; ready requires no native issues, hold permitted. This records a local operator state, not linguistic accuracy certification or verified human approval. A new draft enables a new deliberate review.
- `export ABSENT_ZIP --head H`: requires explicitly ready zero-issue candidate, never overwrites.
- `verify ZIP --head H`: exact read-only packet rebuild from current pinned state.
Successful commands emit JSON/creator credit and exit 0; invalid schema/pin, stale head, invalid edit and unavailable review/export fail with exit 2, diagnostic on stderr. A draft with audit findings is a valid retained state rather than a command failure.

## Output and persistence
The corrected bundle contains corrected.conllu, receipt.json (head/source/patch/draft/candidate hashes, exact changes, before/after native audit), static review.html showing changed fields, SHA256SUMS covering the three payloads. Exact original source bytes are not copied into this packet, but the corrected corpus includes mostly original text; only share lawful fictional/non-sensitive content. HTML uses escaped text, no scripts, remote requests or automatic print. Verify the packet using exact retained workspace/head; older editions require historical pinned workspace backup.

SQLite retains exact source bytes and every draft/review event. POSIX init requests 0600 mode. Keep workspace and independently retained latest head protected; back up consistently only when all writers exited, or use the SQLite backup API. Chain replay detects modified/truncated history relative to that independent external pin. It is not a cryptographic signature or defense against someone who controls both workspace and trusted head. No automatic migration or damaged workspace repair.

## Troubleshooting
Wrong source/patch pin: compare the intended untouched file against its trusted digest. Wrong before/token/line: use locate on the exact original source and author a corrected patch. Stale head: recover last successful command receipt, do not invent/reset. Native issue remains: inspect precise finding and draft correction if supported; unsupported source-format problems need a separately authored corrected source/import, not implicit rewrite. Wrong draft: status shows the newest exact pin; old readiness never transfers. Occupied output or wrong packet: use a fresh absent output; if storage fails mid-write, abandon the incomplete new file then verify a new export. Edited/truncated ledger: stop and restore a known pinned backup.

## Qualification and historical lineage
Five native subprocess tests from clean extraction cover original three-findings fixture, partial/complete draft, exact original preservation, separate ready/hold, reference-specific line/field checks, wrong source/token/before/field/boolean/UPOS/HEAD/no-op/duplicate holds, introduced dependency cycle and incomplete export, concurrent stale writer rejection, modified/truncated history, deterministic exact output, no overwrite and altered packet hold. Independent literal input/output checks for all seven nonempty subsets of three exact authored edits match original bytes and expected remaining issue counts. All fixtures fictional; no actual user conversations, data, weights, training or model quality claims.

Historical SyntaxWeft v0.1.0 source is retained byte-exact, with original MIT and upstream provenance. This is new bounded local corpus annotation workflow v0.1.0. See PROVENANCE.md and the complete canonical attribution license.
