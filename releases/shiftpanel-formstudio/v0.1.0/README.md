# ShiftPanel FormStudio v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. First-party local source with complete canonical attribution license and historical MIT preserved.

## Purpose and intended users
For educators and local software authors creating fictional arithmetic worksheets, FormStudio compiles a strictly typed declarative definition into a standalone, interactive, local HTML file. Input fields, derived whole-number arithmetic and comparison rules are explicit; the user enters values and receives readable derived results plus a copyable exact JSON receipt. Native CLI evaluation and verification reproduce the same receipt from the same pinned definition. No arbitrary expressions, scripts supplied by the form author, model training/inference, deployment, network requests, actual operational calculations or personal records.

Actual StackWeft SW-10-03 Application frameworks / Developer platforms and integration, SWO-0072 Streamlit as named market reference. This project implements the bounded offline declarative form-compiler subset, not Streamlit, arbitrary Python apps, model-backed hosting or vendor parity.

## Dependencies and architecture
Python 3.10+ standard JSON/hashlib/html; no additional Python package. Ordinary browser can open the generated self-contained file locally. Node.js is used only for automated qualification of emitted JS using a minimal DOM harness (tested Node 24.24.0); no npm modules or browser download. No accounts, servers, models or network.
```
Pinned authored form JSON -> strict type/reference/schema validation
         -> fixed first-party evaluator (integer / choice inputs)
         -> ordered derived arithmetic and literal comparison rules
         +-> Python CLI -> byte exact JSON result
         +-> standalone HTML + hash-pinned inline script and restricted CSP
                      -> local user evaluation / manual copy JSON receipt
         -> exact native replay and verification of result or generated page
```
The original ShiftPanel v0.1.0 compiled an offline form with a typed forecast contract. FormStudio reuses original exact hash, JSON encoding and exclusive-output helpers, not the historical training/forecast logic. Its new bounded deterministic worksheet logic does not contain or load model weights. The browser receives no external code or assets; generated script is fixed, supplied data is escaped, and its exact hash is included in a restrictive CSP. No code evaluation, custom script field or dynamic network calls.

## Install and quickstart
Extract the ZIP into a trusted local directory. Verify package:
```sh
python -B package.py --verify
python -B test_formstudio.py
```
Compile the exact included fictional tokens worksheet:
```sh
python -B formstudio.py render fixtures/form.json --pin fcc5cae159995df1d76a6da91d61863b67e4497745f806b17882eb01a076dc7d worksheet.html
python -B formstudio.py verify-page fixtures/form.json --pin fcc5cae159995df1d76a6da91d61863b67e4497745f806b17882eb01a076dc7d worksheet.html
```
Open worksheet.html locally in an ordinary browser. Fill red=3, blue=2, target=5, choose Circle, press Evaluate. The human-readable details give total 5, difference 1, minimum 2 and maximum 3, three comparison rules pass. The status indicates pass and result textarea contains exact JSON. Copy it manually into a new UTF-8 result file including its final line break if you want to keep it. Try red=1, blue=2, target=4, Square: derived total 3, difference -1; status review, not a software error. Editing inputs or Clear invalidates the displayed receipt/details; a new evaluation required. Invalid/blank input produces an error and clears previous output. No automatic file writes, clipboard use or persistence in browser.

Use the CLI without a browser:
```sh
python -B formstudio.py evaluate fixtures/form.json --pin fcc5cae159995df1d76a6da91d61863b67e4497745f806b17882eb01a076dc7d fixtures/pass.json result.json
python -B formstudio.py verify fixtures/form.json --pin fcc5cae159995df1d76a6da91d61863b67e4497745f806b17882eb01a076dc7d result.json
python -B formstudio.py evaluate fixtures/form.json --pin fcc5cae159995df1d76a6da91d61863b67e4497745f806b17882eb01a076dc7d fixtures/review.json review.json
```
The browser-generated JSON byte-for-byte matches original native formatting on the tested cases. After manual copying, save exact UTF-8 with LF, trailing newline and no BOM; exact verification rejects alternate JSON formatting even when values are the same. Native evaluate can reproduce the canonical receipt independently.

## Form contract, data and configuration
The form definition must be a local regular non-symlink UTF-8 JSON file, max 2 MB, with exact schema/title/description/fields/derived/rules, schema shiftpanel.formstudio.v1. Title, description, labels are nonblank printable max 300 chars. Safe unique IDs (all fields/derived/rules share namespace): lowercase ASCII letter-leading, letters/digits/underscore/hyphen up to 32 chars; constructor/prototype reserved. Exact keys only; no user executable expressions.
- 1–20 fields: integer object id/kind/label/min/max, integer bounds within -10,000…10,000; or choice object id/kind/label/choices with 1–20 distinct option id/label pairs. Choice values are opaque declared IDs kept in receipt, not arithmetic operands.
- 0–20 derived objects exactly id/label/op/left/right. Ops add, subtract, min, max. Operands reference existing integer fields or earlier derived values only; no forward/circular refs, no arbitrary formulas. Absolute derived bound 1,000,000.
- 1–20 rule objects exactly id/label/op/left/right. Ops eq, le, ge; operands reference existing integer/derived IDs. All true gives pass; any false gives review. No automated real decision or action.
- Input JSON exact map of all field keys to integers or declared choice ID strings; bool, float, nonfinite, missing/extra/unknown fields rejected. Browser accepts only decimal integer strings without exponent or leading zero (zero itself allowed), then parses bounded safe integer. Examples:
```json
{"red":3,"blue":2,"target":5,"shape":"circle"}
```
For a different fictional form, author a new conforming definition and retain independent exact SHA256. Do not load actual operational, financial, clinical, security or infrastructure scenarios. The sample concerns invented paper tokens only.

## Native CLI reference
All commands take exact spec file plus `--pin SHA256`; no implicit source selection.
- `render SPEC --pin SHA OUTPUT`: validate and compile self-contained HTML to previously absent path; returns output hash.
- `verify-page SPEC --pin SHA OUTPUT`: read-only exact compiled byte replay.
- `evaluate SPEC --pin SHA INPUTS OUTPUT`: validate input values/execute fixed worksheet, write exact JSON at absent path. Both pass and review valid results.
- `verify SPEC --pin SHA RESULT`: re-evaluate receipt's exact input map against pinned spec; compare full canonical bytes, including result/credit/hash and final newline.
Successful commands JSON with creator credit and exit 0, including review evidence; invalid/mismatched input, derived overflow, changed packet or occupied output exit 2 with stderr. Nothing silently overwrites a file. No user-supplied code is executed.

## Output, lifecycle, security and accessibility
HTML contains labeled controls, viewport metadata, keyboard-native submit/reset, readable details and aria-live status, read-only result textarea. Authored text is HTML escaped, embedded data encoded with less-than escaped, and results use textContent/value, not innerHTML. Script has fixed event listeners; form submit prevents default. CSP denies default resources, form/network actions and base URI, permits exact inline script hash. No browser storage, service, external asset, navigation action or auto-copy. This narrow proof is not a full browser security audit or accessibility certification. A native Node harness executed the generated script against supplied synthetic DOM, not an actual desktop/mobile browser. Users can manually open the generated HTML in a supported local browser.

JSON result includes schema/creator/spec_sha256/input values/derived values/rule booleans/status. Exact hash and replay identify reproducible bytes, not user identity or signature. Keep original spec bytes, their independent digest, and chosen result files. There is deliberately no database or persisted browser session; reload starts blank, explicit manual copy or CLI output retained. Separate workspace for each authored revision. No original user records included.

## Troubleshooting
Wrong pin: compare intended exact spec bytes with trusted digest. Invalid definition: check field IDs/types, earlier-only operand references and allowed operation enums. Blank/invalid browser input: fill all fields, use bounded whole number and declared choice, then Evaluate. Review status: inspect false rule labels and chosen fictional values; no automatic correction. If receipt no longer matches edited fields, regenerate deliberate result. Verification fails after manual copy: check UTF-8 no BOM, LF and exact final newline, or regenerate with CLI. Occupied output: choose new absent name, no overwrite. Storage failure: discard newly incomplete output and rebuild to fresh filename. Do not add remote scripts or relax CSP.

## Qualification, version history and rights
Three fresh native tests exercise CLI render/evaluate/verify/verify-page, expected pass/review, exact output and malformed spec/input/pin/overwrites/changed receipts. Independent arithmetic reference across 125 fictional value combinations compares native Python result objects and actual emitted JS byte-for-byte receipts in Node DOM harness, including fixed min/max/add/sub and rule comparisons. The harness checks exact CSP hash, absence of stale output after input edit, invalid inputs and reset; human-readable derived labels also checked. No actual browser device test, user data, service or model. Original ShiftPanel v0.1.0 remains unchanged; FormStudio is this separate defined local worksheet compiler v0.1.0. See PROVENANCE.md and complete licenses.
