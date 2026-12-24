# RightsPin Desk v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. First-party local software; see the complete LICENSE-SYNTHICSOFT-ATTRIBUTION and upstream MIT.

## Purpose and intended users
Dataset librarians, teaching-lab stewards and repository maintainers can use this offline workspace to audit what a saved, minimized DOI metadata response explicitly declares, review changes between successive versions, and deliver evidence to a colleague. A person supplies all snapshots, policy choices and review marks. No consent, identity records, legal conclusions, research data contents, network requests, or actual grants of reuse rights are collected or inferred. `matches-declared-policy` means only that explicit recognized declaration identifiers match your selected identifier list. A checked mark is a review note, not clearance.

Catalogue objective SW-03-04 Rights and consent registries, within Data sourcing and rights; public marketplace receipt-management reference SWO-0259 OneTrust Universal Consent and Preference Management. This release implements only offline dataset-declaration evidence review, not OneTrust services, individual consent management, or full category parity.

## Requirements and installation
Python 3.10+ (stdlib SQLite, ZIP); no dependencies, model files, account or network. Extract the ZIP to a trusted private directory; run `python -B package.py --verify` before use. Run `python -B test_desk.py` for actual subprocess CLI tests. Keep a copy of the workspace head digest separately from the database.

## Data flow and persistent state
```
Pinned minimal local JSON -> exact unchanged RightsPin audit
                          -> append snapshot + explicit policy
                          -> SQLite event ledger -> external head
                                 | human mark against exact evidence
                                 | compare adjacent snapshots
                                 +-> exact HTML / CSV / JSON receipt ZIP
                                     verified by replay from retained DB
```
Each import stores exact minimally supplied source bytes, their independently computed per-record evidence digests, and a sorted explicit allowed identifier list. State replay re-runs original normalization and recomputes linked event digests. A different externally retained head detects rollback or unauthorized rewriting relative to that pin. This is local integrity checking, not a digital signature, external authentication, backup system, or tamper-proof ledger. Keep DB and head pins private. Only reviewed metadata is exported, not the imported source bytes. All rows are present in the report; no silent filter.

## Quickstart
In a POSIX shell from the extracted directory:
```sh
DB=fictional.sqlite
# Never point init at an existing database.
python -B desk.py --db "$DB" init
python -B desk.py --db "$DB" import fixtures/fictional-v1.json --pin 9def3552992d9e5cba2ceca0f41a1c86a05c15c78577c6e2ff8a605ce92252bd --allow CC0-1.0 --head 0000000000000000000000000000000000000000000000000000000000000000
# Copy the head printed by import:
HEAD=REPLACE_WITH_PRINTED_HEAD
python -B desk.py --db "$DB" status --head "$HEAD"
```
`status` lists five fictional DOI references, explicit/missing/multiple/conflict/explicit, respectively. Only reference fiction-1 matches the selected CC0-1.0 policy. Copy its exact evidence digest from status (or any other row you intend to review):
```sh
EVIDENCE=REPLACE_WITH_SELECTED_ROW_EVIDENCE_DIGEST
python -B desk.py --db "$DB" mark 10.99999/fiction-1 --state checked --evidence "$EVIDENCE" --head "$HEAD"
# Use the new head returned by mark:
HEAD=REPLACE_WITH_NEW_HEAD
python -B desk.py --db "$DB" export fictional-review.zip --head "$HEAD"
python -B desk.py --db "$DB" verify fictional-review.zip --head "$HEAD"
python -B desk.py --db "$DB" import fixtures/fictional-v2.json --pin f73594d3a85d83fda662edc9207b76f068495c1d32fc175333e32216b3f80ad3 --allow CC-BY-4.0 --head "$HEAD"
# Copy the latest head from import:
HEAD=REPLACE_WITH_NEW_HEAD
python -B desk.py --db "$DB" compare --head "$HEAD"
python -B desk.py --db "$DB" status --head "$HEAD"
```
Review the resulting statuses and export a new filename. The second snapshot explicitly changes fiction-1 to CC-BY-4.0, retains missing fiction-2, removes fiction-3 and fiction-4, changes the policy result for unchanged fiction-5, and adds fiction-8. All marks reset to unmarked at the new version; repeat only after examining its newly computed evidence.

## Native commands and input reference
All invocations include `--db PATH` before the command. `init` creates an absent database; returns all-zero head. All later commands require `--head SHA256`. `import SOURCE --pin SHA256 --allow ID [--allow ID ...]` accepts a UTF-8 JSON object with exactly `data`, each record exactly `attributes`, each attributes object exactly `doi` plus `rightsList`. A legal-shaped fictional example:
```json
{"data":[{"attributes":{"doi":"10.99999/fiction-1","rightsList":[{"rightsIdentifier":"CC0-1.0","rightsUri":"https://creativecommons.org/publicdomain/zero/1.0/","rights":"CC0"}]}}]}
```
DOI syntax and declaration status follow original RightsPin; the desk accepts max 1,000 rows, 20 declarations each, 300 characters per field and 2,000,000 source bytes. DOI strings are ASCII without whitespace, source fields contain no control characters. Do not provide names, emails, titles, research content or credentials; the desk refuses any extra metadata fields. No DOI lookup occurs. Identifiers are exact canonical recognized names such as MIT, Apache-2.0, CC0-1.0, CC-BY-4.0. The source-recognized list comes from `rightspin.KNOWN`. Duplicate JSON keys, DOI records and policy identifiers are rejected.

- `status --head H`: current row status, policy match or review, evidence hash and human mark.
- `mark DOI --evidence SHA256 --state checked|deferred|clarification-needed --head H`: explicit latest-version note; repeats are explicit further event records, not votes.
- `compare --head H`: compares latest two snapshots; added/removed/declaration-changed/policy-changed/unchanged. Declaration change takes precedence over policy changes.
- `export ABSENT_ZIP --head H`: creates the exact report bundle; never overwrites an existing file. If storage fails mid-write, discard the incomplete new output after checking it, then use a fresh filename.
- `verify ZIP --head H`: read-only exact byte replay against the current pinned DB, including manifest. A previous-version ZIP against a later head intentionally fails. Keep old pinned DB backups if needed.
- Successful commands return JSON with creator credit and exit 0; rejected inputs, mismatched pins, malformed state and output conflicts return exit 2, stderr error. No implicit workflow actions.

## Review bundle and configuration
Open review.html locally in a browser or print it yourself; no scripts, external assets or automatic print. review.csv is a sortable table, receipt.json includes exact head/source hash, policy and comparisons. SHA256SUMS covers all three payloads. SQLite stores append-only application events; concurrent local writers using stale heads fail. The workspace is designed for moderate local metadata snapshots and replays the history per action; not suitable for high-volume service operation. DB permissions are 0600 at init on POSIX. Protect backups and use the SQLite backup API or copy only after the CLI process exits with no concurrent writers. No silent migration or compatibility claim for older DB schemas.

## Troubleshooting
Wrong head: retrieve the known current external head from the prior successful receipt; do not invent or reset it. Wrong source pin: recompute SHA-256 of the intended untouched snapshot and compare it to the independently saved pin. Review result: resolved declaration and policy match are not legal conclusions; seek actual license authority separately. Invalid DB chain or truncation: stop, restore a separately retained known pinned backup; no repair is attempted. Missing predecessor: import two snapshots to compare. Output mismatch: relinquish the copy as unverified; export a fresh one from an independently pinned snapshot history.

## Qualification and history
Six actual subprocess tests cover seven declaration statuses, external pin and stale heads, conflicting malformed inputs, mark scope/revision reset, exact eight-DOI changes, deletion/modified ledger detection, exclusive export, report manifest, deterministic rebuild and altered ZIP rejection. Synthetic fictional fixtures only, no model training, live user data, external service, or legal assurance. Source is RightsPin v0.1.0 (release commit 91f195fbbe737784ed218e6d5217d2d315df3863); the original standalone tool remains unchanged. No original fitted model or data is distributed or used here. See PROVENANCE.md and upstream provenance. Version 0.1.0 is this desk's initial defined offline workflow.
