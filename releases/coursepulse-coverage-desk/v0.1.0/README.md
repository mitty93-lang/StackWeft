# CoursePulse Coverage Desk v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. First-party local software with exact canonical attribution license and historical MIT source rights.

## Purpose and intended users
For an educational data-processing class or local documentation author creating fictional course-level daily counters, Coverage Desk checks a declared presentation roster and planned weeks, distinguishes observed zero from absent observations, retains exact source revisions, and produces a reviewed weekly evidence report. Every planned week has a visible complete/incomplete state and explicit local checked/deferred mark; incomplete weeks cannot be marked checked. A new source revision invalidates prior marks and reports exact arrived, changed or newly missing daily observations. No real learner records, per-person tracking, grading, predictions, operational classroom planning or service action.

Actual StackWeft SW-20-02 Learning management add-ons / Education and labor development; SWO-0486 Open edX Aspects learning analytics named market reference only. This bounded implementation is offline fictional aggregate coverage and document preparation, not Open edX, hosted LMS, learner analytics or vendor parity. Historical CSV field clicks is retained for source schema compatibility; new fixture values are invented aggregate counters, not user behavior.

## Installation and architecture
Python 3.10+ stdlib SQLite, CSV, JSON, ZIP. No packages, accounts, network, model or external service. Extract into trusted local folder, run `python -B package.py --verify` and `python -B test_coverage.py`.
```
Pinned planned course/presentation roster and inclusive week counts
           -> immutable local SQLite plan event
           -> exact fictional aggregate CSV revision
           -> original CoursePulse parse and weekly coverage logic
           -> planned week/day coverage, observed zeros distinct from gaps
           -> explicit current-evidence checked/deferred marks per week
           -> exact adjacent-revision changes and report packet
           -> byte-exact local replay verification
```
Historical CoursePulse v0.1.0 validates aggregate rows and computes complete seven-day sums without filling missing days. Coverage Desk calls those exact native functions only, extends them to the full declared roster including wholly absent weeks/presentations, adds exact version-bound review and change evidence, and never executes historic prediction/training. SQLite writes are serialized with expected external head; full event chain replays on every command. Moderate local archive only.

## Quickstart: fictional paper and card exercise
From clean extraction (POSIX terminal):
```sh
DB=fictional.sqlite
python -B coverage.py --db "$DB" init fixtures/plan.json --pin 222f4f5ff78c44f7aed4ce2c636f5165f424ddc30834920ca47ac50467c91c42
HEAD=REPLACE_WITH_PRINTED_HEAD
python -B coverage.py --db "$DB" import fixtures/snapshot-v1.csv --pin 03848ee64be71aa7df1d8079349c04adc635da069f8ecd47faf1a2efa7a0ef72 --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B coverage.py --db "$DB" status --head "$HEAD"
```
Four planned weeks appear in sorted presentation/week order: cards/p2 week 0 complete zero, cards/p2 week 1 entirely missing, paper/p1 week 0 complete 28, paper/p1 week 1 missing day 10. Copy the actual exact evidence digest for each row and latest head after each successful mark:
```sh
PIN=REPLACE_WITH_CARDS_WEEK_0_EVIDENCE
python -B coverage.py --db "$DB" mark cards p2 0 --state checked --evidence-pin "$PIN" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
PIN=REPLACE_WITH_CARDS_WEEK_1_EVIDENCE
python -B coverage.py --db "$DB" mark cards p2 1 --state deferred --evidence-pin "$PIN" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
PIN=REPLACE_WITH_PAPER_WEEK_0_EVIDENCE
python -B coverage.py --db "$DB" mark paper p1 0 --state checked --evidence-pin "$PIN" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
PIN=REPLACE_WITH_PAPER_WEEK_1_EVIDENCE
python -B coverage.py --db "$DB" mark paper p1 1 --state deferred --evidence-pin "$PIN" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B coverage.py --db "$DB" export first-reviewed.zip --head "$HEAD"
python -B coverage.py --db "$DB" verify first-reviewed.zip --head "$HEAD"
```
All four weeks must be explicitly marked for export. An incomplete week requires deferred and retains missing day list/blank total; a complete week can be checked or deferred. No automatic approval, filling or forecast.

New source revision:
```sh
python -B coverage.py --db "$DB" import fixtures/snapshot-v2.csv --pin 41aa7551d011e8f16b35fa4a33f1bba9b027260e43e9bdf0c9756a7cd1c4675a --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B coverage.py --db "$DB" compare --head "$HEAD"
python -B coverage.py --db "$DB" status --head "$HEAD"
```
Now cards/p2 week0 day6 (previously observed zero) is absent, so total becomes blank. Paper/p1 week0 day3 changes 4 to 9, total 33; week1 day10 arrives at 2, complete total 2. All four marks clear, even unchanged values, requiring new explicit evidence-based review. Earlier packet verifies only with its historical pinned database state. No claim of actual educator review or learner activity.

## Source schema and configuration
Plan is regular local non-symlink UTF-8 JSON ≤2 MB, exact schema/presentations, schema coursepulse.coverage.v1. 1–30 unique course/presentation pairs. Each entry exactly course/presentation/weeks: lowercase ASCII letter-leading IDs with letters/digits/underscore/hyphen up to 50 chars; weeks integer 1–30, week 0 consists of days 0–6, each following week seven days. Example:
```json
{"schema":"coursepulse.coverage.v1","presentations":[{"course":"paper","presentation":"p1","weeks":2}]}
```
Source CSV regular UTF-8 ≤2 MB, exact ordered header:
```csv
course,presentation,day,clicks
paper,p1,0,1
paper,p1,1,0
```
1–6,300 rows per snapshot; declared course/presentation only; day unsigned canonical integer 0…209 within its declared weeks; clicks unsigned canonical 0…1,000,000,000 as original native schema. No sign, whitespace, float, missing quantity, duplicate daily pair or extra fields. Blank rows not accepted. Source need not contain every planned day/presentation; absent rows remain missing, not numeric zero. Native weekly sums only when all seven days explicitly observed. These are fictional aggregate spreadsheet values; no actual student activity, names, IDs, demographics, enrollment or assessment data. No source sorting/reconstruction or forecasting.

## Native CLI reference
All calls `coverage.py --db PATH COMMAND`. Every non-init action requires independently retained current `--head SHA256`.
- `init PLAN --pin SHA`: validate exact plan/create absent workspace.
- `import CSV --pin SHA --head H`: append complete independently supplied snapshot revision; clears all marks.
- `status --head H`: all planned rows with exact daily counts/null, complete_total or null, status, missing days, evidence hash and review mark.
- `mark COURSE PRESENTATION WEEK --state checked|deferred --evidence-pin SHA --head H`: one explicit local mark on exact current source-bound row; incomplete requires deferred. No repeated marks, stale selection or real person approval. To change a mark, submit a deliberate new snapshot revision.
- `compare --head H`: latest two snapshots, exact week totals/status and each daily change classified arrived/missing-now/changed. At least two imports required.
- `export ABSENT_ZIP --head H`: all planned weeks marked, deterministic report only; no overwrite.
- `verify ZIP --head H`: read-only exact report rebuild.
Successful commands JSON/credit and exit 0. Invalid input/pin, stale head, incomplete checked mark, duplicate/unknown mark, unready export, occupied or changed artifact exit 2 with stderr. Valid incomplete observations are visible evidence, not command failure.

## Output, persistence and privacy
weeks.csv exact planned presentation/week order, status, complete total (blank if incomplete), semicolon-separated missing days, explicit mark and evidence digest. evidence.json includes exact source/plan/head pins, complete row/day values, current marks and latest revision comparison if available. review.html static escaped table, no scripts/remote resources. SHA256SUMS covers all three payloads. No original source CSV copied to packet; fictional aggregate values retained. Open HTML locally or print manually; no automatic print/share/deployment.

SQLite stores exact pinned plan/history/source bytes and mark events. POSIX init requests 0600. Retain DB and independent trusted current head; back up consistently with all writers exited or use SQLite backup API. Chain replay detects changed/truncated history relative to independent head, not someone controlling both. No identity/authentication, secure signing, actual learner monitoring, model or migration/repair. Older packet requires historical DB/head. No source download or external service.

## Troubleshooting
Wrong source pin: compare exact source with independently retained digest. Invalid CSV header/column: use exact four fields only and no student-level information. Missing weeks: preserve missing, defer as explicit review. Complete zero distinct from missing. Stale row evidence or head: inspect latest status and use current pin; do not reuse marks or invent reset. Changed source needs separate explicit import and fresh review. Wrong output path: choose new absent filename. If storage fails mid-write, abandon incomplete file and verify fresh output. Corrupted ledger: restore independently trusted pinned backup; no repair attempted.

## Qualification and history
Four fresh native subprocess tests cover complete fictional roster (zero, missing, changed and arriving days), explicit checked/deferred mark and reset, malformed quoted CSV, extra fields, wrong/duplicate/outside/negative rows and source pin, stale concurrent process, edited/truncated ledger, no overwrite/changed packet and exact deterministic output. Independent reference enumerates all 128 presence masks of seven fictional days and checks missing days, all seven exact stored values and complete-or-null total. No actual learner records, forecasts/model quality, real educational decision or service qualification. Historical CoursePulse v0.1.0 remains unchanged; new bounded local Coverage Desk begins v0.1.0. See PROVENANCE.md and full licenses.
