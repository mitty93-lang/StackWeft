# SpotLedger Classroom v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. First-party local software, complete canonical attribution license and original historical MIT source rights included.

## Purpose and intended users
For an educator or self-guided learner studying elementary probability calibration and evaluation, this classroom workspace lets the author define a fictional binary-outcome exercise, pin its separately retained answer key, collect an exact set of predeclared probability submissions before reveal, and compare their proper squared-error scores against a fixed 0.5 baseline. It also displays five probability buckets and a simple fixed-size toy review list with actual positives. No actual learner records, model use, forecasting, target selection in real settings, grading/placement or certification. The included examples are invented colored bead draws.

Actual StackWeft SW-20-06 AI skills and workforce training / Education and labor development. SWO-0156 Kaggle Learn Intro to Machine Learning is a named market reference. This is a bounded offline probability evaluation lesson, not a Kaggle course, certification, model training pipeline or service parity.

## Installation and architecture
Python 3.10+ stdlib SQLite, JSON, fractions and ZIP. No package dependencies, accounts, network, model or data download. Extract into trusted local directory. Verify `python -B package.py --verify`; run `python -B test_classroom.py`.
```
Pinned fictional challenge (case prompts, named submissions, toy capacity)
                 + independently retained answer file digest
                          -> local immutable SQLite challenge event
                          -> exact probability submissions (all named required)
                          -> explicit answer reveal after all commits
                          -> original SpotLedger metric evaluator
                               + independent rational score/bucket oracle
                          -> fixed half-probability baseline comparison
                          -> report JSON/HTML + manifest -> exact replay
```
Original SpotLedger v0.1.0 includes mathematical Brier and calibration evaluation routines. Classroom uses native evaluate for the authored toy case IDs, together with an independent exact rational integer-thousandths reference. Its historical function requires an input shape with coded features; a single constant opaque adapter shape is constructed for every fictional case solely to satisfy that schema. Values are not physical observations or used in scoring; no historic solar source records, model, inference or training is loaded. The new workspace is an explicit pre-submission/reveal educational lifecycle, not an operational forecasting tool.

## Quickstart: six invented bead draws
From clean extraction, POSIX terminal:
```sh
DB=beads.sqlite
python -B classroom.py --db "$DB" init fixtures/challenge.json --pin a94cb14cd9ebe89e1a87b9a2c72b89aec06a727cc20dfbdcadedacb0bad760d9 --answer-pin fa18c7e33be959e58e3db3d5cbea87311788ecf217cfb24f1b2b4a6f6977311c
HEAD=REPLACE_WITH_PRINTED_HEAD
python -B classroom.py --db "$DB" challenge --head "$HEAD"
python -B classroom.py --db "$DB" submit strong fixtures/strong.json --pin eceaefa0c10831abb893579d33aed2cc34cd11bccd54d17110be5d2a71edcdd3 --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B classroom.py --db "$DB" status --head "$HEAD"
python -B classroom.py --db "$DB" submit weak fixtures/weak.json --pin a2d8e360fd76e3234d14d316171ced979ef48d1565eb48b6e97a84308c90102b --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B classroom.py --db "$DB" reveal fixtures/answer.json --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B classroom.py --db "$DB" report --head "$HEAD"
python -B classroom.py --db "$DB" export lesson-report.zip --head "$HEAD"
python -B classroom.py --db "$DB" verify lesson-report.zip --head "$HEAD"
```
The included answer file is visible as reproducible demo material, not a secret exam. In a real authored fictional practice exercise, the author may hold the answer file separately and give participants only prompts and source digest; the software does not guarantee answer secrecy or secure testing. Before both named submissions, reveal, report and export are refused. Each mutation gives new exact external head; record it. Once revealed, no submission can be changed or added. The six-case strong scripted probabilities have Brier 29/300 (about 0.09666667) vs fixed 1/4; weak has 63/100. Two toy items selected by descending probability include two true for strong and zero true for weak. These are illustrative authored inputs, not observed human/model performance.

## Source data contracts and configuration
Regular no-symlink UTF-8 JSON files ≤2 MB. Challenge exactly schema/title/cases/attempts/budget with schema spotledger.classroom.v1. 1–1,000 cases, each exactly id/prompt. ID lowercase ASCII letter-leading, letters/digits/underscore/hyphen max 64, unique. Prompt/title nonblank printable ≤500 chars. 1–20 unique named attempt IDs; constant-half reserved for built-in baseline. Budget integer 1…number of cases, fixed in challenge before submissions. This is only a toy reading-list capacity for an educational exercise, never a real-world selection or allocation tool. Minimal:
```json
{"schema":"spotledger.classroom.v1","title":"Fictional bead exercise","cases":[{"id":"a","prompt":"Will an invented blue bead be drawn?"}],"attempts":["practice"],"budget":1}
```
Submission JSON exactly schema/challenge_sha256/probabilities_thousandths. Every challenge ID exactly once, integer 0–1,000 representing p/1000; booleans, floats, missing/extra entries rejected. Example:
```json
{"schema":"spotledger.classroom.v1","challenge_sha256":"REPLACE_WITH_EXACT_CHALLENGE_DIGEST","probabilities_thousandths":{"a":750}}
```
Answer JSON exactly schema/challenge_sha256/labels, every ID with exact boolean. Example:
```json
{"schema":"spotledger.classroom.v1","challenge_sha256":"REPLACE_WITH_EXACT_CHALLENGE_DIGEST","labels":{"a":true}}
```
Pin exact challenge and answer file digests independently before init. Author may keep answer separate until declared submissions complete. No actual personal records, student names, behavioral or physical observation data. IDs are fictional labels only, not anonymization.

## Mathematical lesson
Brier is average squared probability error against binary 0/1 outcomes; lower is better in this exact fictional exercise. Exact rational numerator uses integer thousandths, denominator number of cases ×1,000,000. Native rounded eight-decimal score independently compared with rational value. Fixed constant 0.5 comparator is predeclared, not fitted from answer labels. Calibration buckets [0,.2), [.2,.4), [.4,.6), [.6,.8), [.8,1] record count, exact mean probability fraction or null if empty, and count of true labels. Review list sorts by decreasing submitted probability then lexical case ID and takes exactly declared capacity, with count of true labels. It illustrates finite toy ordered-list evaluation only. Score differences are exact rational subtraction against half baseline, not confidence intervals, causal effects or broader competence.

## Native CLI
All commands use `classroom.py --db PATH COMMAND`; non-init requires exact current `--head SHA256`.
- `init CHALLENGE --pin SHA --answer-pin SHA`: absent workspace, retains challenge+answer digest only, not answer bytes.
- `challenge --head H`: read-only authored prompts and challenge pin.
- `submit ATTEMPT INPUT --pin SHA --head H`: exactly one named complete pinned probability file before reveal; no editing.
- `status --head H`: named submitted/missing states, whether answer revealed, no answer content.
- `reveal ANSWER --head H`: exact originally pinned answer and complete submitted attempts required; one explicit event.
- `report --head H`: after reveal, exact baseline and named attempt metrics.
- `export ABSENT_ZIP --head H`: after reveal, deterministic local report, never overwrites.
- `verify ZIP --head H`: exact read-only rebuild from retained state.
Valid commands JSON/credit exit 0; invalid input, early/changed reveal, duplicate submission, stale head, unavailable report and changed/occupied output exit 2, diagnostic stderr. No automated decisions, actual certification or external contact.

## Output, persistence and privacy
Report ZIP contains report.json with source/answer/head pins, per-submission digest, exact Brier and calibration summaries, fixed baseline comparison, toy review IDs/counts; review.html static escaped table; SHA256SUMS covers both. No actual answer file or input text list copied to output; report metrics reveal aggregate outcomes by design after explicit reveal. Can open HTML locally or manually print. No automatic sharing or external scripts/requests.

SQLite retains exact challenge bytes, original answer pin, committed probability bytes and answer bytes only after valid reveal. POSIX init requests 0600; keep database, answer files and independently retained head in trusted local storage. Copy backups consistently after writers exit or use SQLite backup API. Full chain replay detects modified/deleted history relative to the independent head, not actor altering both. A publicly known low-entropy answer key digest is not cryptographic secrecy; no user authentication, exam security, access control, encryption, source certification or migration. New exercise uses new workspace. No data about actual learners and no automatic scoring beyond authored fictional cases.

## Troubleshooting
Wrong input/answer pin: compare intended exact file with originally trusted digest. Early reveal: complete every named attempt; don't invent missing results. Wrong head: recover exact latest command receipt, no reset. Invalid probability value: use integer thousandths, not percentages/floats/bools. Incorrect submitted file: preserve current evidence and create new separate exercise workspace, never silently overwrite. Changed or occupied output: fresh absent path; if storage fails mid-write, abandon new incomplete file and verify fresh export. Corrupted ledger: restore independently trusted consistent backup; no automatic repair.

## Qualification and lineage
Four fresh native tests cover exact pre-submission/reveal flow, strong vs weak literal fixture and fixed half baseline, early/wrong answer reveal, commit duplication, invalid probabilities and input pin, stale competing processes, edited/deleted history, exact deterministic output and changed/occupied packet. Independent exhaustive checks for every thousandths probability 0…1000 and both boolean labels (2,002 comparisons) match rational Brier, buckets and native evaluator. No actual learning outcomes, model performance/real-world forecasts or certification. Original SpotLedger v0.1.0 remains unchanged; this version is the distinct educational Classroom workflow v0.1.0. See PROVENANCE.md.
