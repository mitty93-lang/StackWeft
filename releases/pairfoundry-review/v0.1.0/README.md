# PairFoundry Review v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. First-party local software; complete attribution license and retained historical MIT included.

## Purpose
For a dataset author or local teaching lab preparing fictional pairwise comparison exercises, PairFoundry Review takes a pinned batch of prompts and two candidate responses, presents two explicitly numbered review slots with reversed display orientation, records deliberate choices, and holds unresolved disagreements until a separate explicit resolution. It exports selected preferred/other pairs into stable family-grouped fit and test files, together with an exact audit receipt. It does not train, call, deploy, or evaluate a language model; it produces manually marked example data. Test fixture choices are scripted, not evidence of independent human judgments.

Catalogue SW-05-06 Preference dataset creation, domain Labeling and synthetic data; SWO-0261 Surge AI Human preference and RLHF data services (market context only). PairFoundry Review implements the bounded local pairwise labeling and dataset-preparation subset, not a provider service, workforce, identity system, quality certification, or RLHF training pipeline. The original PairFoundry v0.1.0 transforms numeric profiles into pairs. This independent interactive variant uses original deterministic split logic on declared case families but neither reads nor reproduces its historical data or weights.

## Installation and dependencies
Python 3.10+ with bundled standard SQLite, json, hashlib, zipfile. No package installation, network, credentials, or server. Extract the ZIP into a private working directory. Run `python -B package.py --verify` and `python -B test_review.py`. The included fixture has five fictional, non-sensitive examples. Keep local DB, externally retained latest head pin and output files in a private location.

## Architecture
```
Pinned original prompt/options JSON
   -> schema, normalized duplicate and family boundary checks
   -> append immutable source event to SQLite
   -> slot one panel -> explicit left/right/tie/skip
   -> reversed slot two panel -> explicit left/right/tie/skip
   -> consensus OR disagreement requiring resolution panel
   -> group-stable fit/test JSONL plus review receipt and HTML
   -> independently retained DB/head -> byte exact bundle verification
```
Each panel carries a hash over exact case content, slot and order. Votes bind to that panel pin and the current external head, preventing stale or substituted panels and double votes. Reversing presentation order mitigates fixed left/right ordering in this narrow workflow; it is not a scientific randomization claim. Review slots are logical and do not authenticate different people or enforce secrecy from a computer owner. Appending under a SQLite write transaction performs expected-head comparison; two simultaneous writers using the same head cannot both silently succeed. Whole ledger is replayed on each action; this is a local moderate-size workspace rather than a hosted multi-user system.

## Quickstart
From clean extraction, use terminal commands (POSIX examples):
```sh
DB=fictional-review.sqlite
python -B review.py --db "$DB" init fixtures/fictional.json --pin efc626b156a9f5c8b872ad04e2e06196b260f064263abb625937cacb6402afbb
# Retain the exact head from init:
HEAD=REPLACE_WITH_PRINTED_HEAD
python -B review.py --db "$DB" next --slot one --head "$HEAD"
```
The command returns a panel containing case, slot, prompt, left, right and panel_sha256. For the first example choose the preferred displayed answer, e.g. the option "A circle." Copy the displayed exact panel digest and the correct relative side:
```sh
PANEL=REPLACE_WITH_EXACT_PANEL_DIGEST
python -B review.py --db "$DB" vote a --slot one --panel "$PANEL" --choice left --head "$HEAD"
# Choose right instead if A circle is displayed on the right.
# Replace HEAD with the latest successful vote head every time:
HEAD=REPLACE_WITH_NEW_HEAD
python -B review.py --db "$DB" next --slot one --head "$HEAD"
```
Continue until the returned `panel` is null, then use `next --slot two` and vote on each new displayed panel, independently choosing rather than copying left/right. Use `status --head` to find completion status. For a disagreement, `next --slot resolve` returns the next unresolved panel. A deliberate tie/skip in both slots or after adjudication excludes the pair.
```sh
python -B review.py --db "$DB" status --head "$HEAD"
python -B review.py --db "$DB" next --slot resolve --head "$HEAD"
# For each returned disagreement panel, vote explicitly as above with --slot resolve.
python -B review.py --db "$DB" export reviewed.zip --head "$HEAD"
python -B review.py --db "$DB" verify reviewed.zip --head "$HEAD"
```
If either original slot remains incomplete or there is an unresolved disagreement the export is refused before opening its destination. The automated workflow in `test_review.py` deliberately makes case b disagree, cases c/e tie/skip, and resolves b explicitly. It produces exactly two fit and one test pairs, two omitted, and no family crossing. Run the tests for this reproducible scripted exercise; actual manual choices can differ.

## Native CLI reference
Every invocation starts `review.py --db PATH`. Existing workspace operations require `--head SHA256` exact latest externally retained digest.
- `init SOURCE --pin SHA256`: source JSON in an absent DB, checks source hash and complete schema before DB creation.
- `next --slot one|two|resolve --head H`: read-only next available exact panel. Original slots are deliberately separate; resolve only offers cases with differing completed original slot decisions.
- `vote CASE --slot SLOT --panel SHA256 --choice left|right|tie|skip --head H`: one irreversible append for specified slot; inconsistent or repeated slot is held. If the wrong mark was submitted, preserve that evidence and start a new workspace from the same pinned source; no silent correction operation is implemented.
- `status --head H`: per-case family split and pending/consensus/disagreement/adjudicated/omitted state. No individual source text here.
- `export ABSENT_ZIP --head H`: complete-only exact packet; will not overwrite.
- `verify ZIP --head H`: exact read-only rebuild against unchanged state. Exit 0 for valid operations; exit 2 for held/invalid source, stale head, incomplete export, occupied output or malformed ledger, diagnostic on stderr.

## Source schema and privacy
UTF-8 JSON, exactly schema + cases. 1–500 records, maximum source 2,000,000 bytes. IDs/families unique lowercase ASCII label identifiers (family repetition allowed; case ID unique). prompts and options 1–2,000 characters, normalized nonblank, no disallowed control or format characters. Example:
```json
{"schema":"pairfoundry.review.v1","cases":[{"id":"sample","family":"shapes","prompt":"Choose a round object.","a":"Circle.","b":"Square."}]}
```
Normalized NFKC, casefold and whitespace collapse detect equivalent options, swapped duplicate prompt/options, and the same normalized prompt assigned to different families. Semantically related paraphrases must be grouped by the source author; the app does not guarantee all leakage is detected. Partition is stable using upstream PairFoundry split over family tuple; small datasets may yield an empty fit or test partition. This is reported, not artificially adjusted. Source bytes are retained in the SQLite database: use only authorized fictional/non-sensitive content, no actual user chats, personal identities or confidential records. No automatic PII detector or encryption is represented.

## Outputs
reviewed.zip contains fit.jsonl/test.jsonl, receipt.json, static review.html and SHA256SUMS. Each accepted row contains id, family, prompt, preferred, other, and basis (consensus or adjudicated). Ties/skips do not become preference pairs, but remain counted in the receipt. The receipt binds external workspace head and original source digest, all case states, partition counts and omission count. HTML presents states only, not raw prompt/option contents, and has no script/network references. It can be opened or printed manually. Exact byte verification requires retained matching DB and independently retained head; no signature, external identity verification, or model-quality claim. Exports are deterministic from same state. If storage fails mid-write, abandon the incomplete new file and create a new absent output after verification.

## Persistence, troubleshooting and qualification
On POSIX init uses 0600 permissions. Keep the local workspace protected and back up both DB and its independently retained head after all writers exit (or use SQLite consistent backup). Full chain validation detects edits and truncation relative to a saved external head. It does not prevent someone controlling both DB and head from constructing a different history. Stale head: retain the actual successful predecessor receipt, not an invented reset. Panel mismatch: open the correct fresh panel; another writer may have completed the slot. Invalid ledger: stop and restore a known pinned backup; there is no repair or silent migration. No active external interfaces or permissions are needed. Scope is local human labeling, not service parity; prior source v0.1.0 remains unchanged.

Five native subprocess tests from clean extraction cover actual CLI completion, reversed sides, consensus and adjudication, omissions, family split, wrong slot/hash, stale head, duplicate marks, duplicate/equivalent source, cross-family normalized prompt, unknown fields, tamper/truncation, two simultaneous writer race, manifest and exact export replay. See PROVENANCE.md for original source and rights. No training/model inference, actual independent reviewers, or quality claims.
