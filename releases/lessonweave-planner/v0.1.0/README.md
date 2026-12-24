# LessonWeave Planner v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. First-party local curriculum authoring software with complete canonical attribution license and historical MIT rights.

## Purpose and intended users
A lesson author, educator or classroom exercise designer can organize authored learning objectives, prerequisite relationships, alternative practice activities and a time budget into a deliberate lesson sequence. The Planner retains every submitted draft, checks coverage and ordering, requires explicit separate readiness review, and exports distinct learner-facing materials and teacher-only answers/notes. It never grades a person, profiles learners, recommends placement, collects educational records, or creates generative answers.

Actual StackWeft catalogue SW-20-05 Curriculum development, domain Education and labor development. SWO-0036 Khanmigo is the named teacher-tools market reference only. This software covers offline authored lesson sequencing and edition preparation, not Khanmigo, live tutoring, model-generated curriculum, student administration or broad vendor parity. All supplied examples are authored fictional educational exercises; no actual learner assessment or identity.

## Installation and dependencies
Python 3.10+ with standard SQLite, JSON, ZIP; no packages, accounts, network connection or teacher service. Extract the ZIP to a private local directory. Run `python -B package.py --verify`. Run `python -B test_planner.py` for native qualification. An educator must supply authorized original curriculum content only.

## Architecture
```
Pinned authored curriculum (objectives, prerequisites, activities, answers)
            -> immutable SQLite source event
            -> explicit ordered activity selection file (exact pin)
            -> prerequisite, time budget, required coverage findings
            -> retained draft and adjacent-version comparison
            -> separate explicit ready/hold decision against exact draft pin
            -> learner HTML/JSON or teacher answer/notes HTML/JSON + manifest
            -> exact archived edition verification against retained DB/head
```
The exact original LessonWeave v0.1.0 action taxonomy is reused as four declared educator choices; no historical model, data or inference/training is used. The new Planner evaluates explicit authored objective/sequence constraints only, rather than producing model estimates. Each mutation runs a SQLite write transaction bound to an externally retained expected head; the full linked event history is replayed on every operation. It is a moderate local workspace, not a hosted multi-user education system.

## Quickstart: fictional shapes and patterns workshop
From clean extraction in a POSIX terminal:
```sh
DB=shapes.sqlite
python -B planner.py --db "$DB" init fixtures/curriculum.json --pin 0d0281a9540ca9c776447c67c68f84baa106f1300daa23de15bf77cb245edd46
# Copy the exact head printed:
HEAD=REPLACE_WITH_PRINTED_HEAD
python -B planner.py --db "$DB" catalogue --head "$HEAD"
python -B planner.py --db "$DB" draft fixtures/draft-held.json --pin 5c8b9125842f571913b04993ce9238b4dbcf4bf28e57394d68450af49067866d --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
PLAN=REPLACE_WITH_PLAN_SHA256_FROM_DRAFT
python -B planner.py --db "$DB" status --head "$HEAD"
python -B planner.py --db "$DB" review hold --plan-pin "$PLAN" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B planner.py --db "$DB" draft fixtures/draft-ready.json --pin ffaa19db2cf56fb36bcaf84044dfda55401f9ca7213c4dc5ac02eb3d81bbd5ea --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
PLAN=REPLACE_WITH_NEW_PLAN_SHA256
python -B planner.py --db "$DB" compare --head "$HEAD"
python -B planner.py --db "$DB" status --head "$HEAD"
python -B planner.py --db "$DB" review ready --plan-pin "$PLAN" --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B planner.py --db "$DB" export learner workshop-learner.zip --head "$HEAD"
python -B planner.py --db "$DB" export teacher workshop-teacher.zip --head "$HEAD"
python -B planner.py --db "$DB" verify learner workshop-learner.zip --head "$HEAD"
python -B planner.py --db "$DB" verify teacher workshop-teacher.zip --head "$HEAD"
```
The first fictional draft is held: side counting occurs before recognizing shape, creating a pattern occurs before pattern continuation, and the required pattern objective is missing. The second plan sequences shape, count, pattern and uses exactly 30 of 30 minutes. It remains unreviewed until an explicit ready decision. The optional extension may be omitted. Teacher edition contains authored answers and preparation notes, learner edition excludes these fields. Review these locally, then optionally print manually. Do not share the teacher ZIP or SQLite file with learners.

To revise a prepared lesson, use:
```sh
python -B planner.py --db "$DB" draft fixtures/draft-revise.json --pin 64d9696c6fcd35091e53083831977c50716d542cfb9ce5251db3dfe6fd7a3311 --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B planner.py --db "$DB" compare --head "$HEAD"
python -B planner.py --db "$DB" status --head "$HEAD"
```
The new draft replaces the longer count activity with the shorter exercise, uses 26 minutes and has no inherited ready decision. Make another explicit ready/hold decision on its exact plan pin; use fresh edition filenames. Older editions can be verified only using their separately pinned retained historical workspace state.

## Source, selection and configuration contracts
Source is exact UTF-8 JSON object schema/title/budget_minutes/objectives/activities. Maximum 2 MB, 1–100 objectives, 1–500 activities. Budget integer 1–600 minutes. IDs lowercase ASCII letter-leading with letters/digits/underscore/hyphen, at most 64 characters. Text fields printable nonblank 1–1,000 characters. Objective fields exactly id/title/required/requires (boolean required, distinct prerequisite-ID list). The prerequisite graph must be acyclic and existing IDs only. Every objective has at least one authored activity. Activity fields exactly id/objective/action/minutes/prompt/answer/facilitator_note; integer duration 1–600 minutes. Action explicitly selected by content author from original LessonWeave set:
- review_prerequisite
- practice_then_check
- extend_with_feedback
- maintain_and_review

The input fixture is a complete example. Minimal one-activity source:
```json
{"schema":"lessonweave.planner.v1","title":"Fictional count exercise","budget_minutes":5,"objectives":[{"id":"count","title":"Count objects","required":true,"requires":[]}],"activities":[{"id":"cards","objective":"count","action":"practice_then_check","minutes":5,"prompt":"How many dots in •••?","answer":"Three.","facilitator_note":"Use a printed card."}]}
```
A separate pinned selection is an ordered JSON array of existing unique activity IDs, 1–500, e.g. `["cards"]`. Source and exact selection file bytes are retained, not replaced by a normalized guess. An objective's prerequisites must appear earlier in the selected sequence, time sum must not exceed budget, all required objectives must appear. Optional prerequisites become necessary if a selected activity depends on them. Invalid order/budget/coverage remains as a draft with findings; unknown/duplicate/malformed selection is rejected without being committed. The app does not generate a plan, decide academic quality or prove learning.

## CLI reference
All commands use `planner.py --db PATH COMMAND`. Every non-init operation requires `--head SHA256`, latest successful externally retained head.
- `init SOURCE --pin SHA256`: initialize absent local DB.
- `catalogue --head H`: read-only authored objective/activity list, omitting answer and facilitator_note fields.
- `draft SELECTION --pin SHA256 --head H`: exact source file pin and ordered selection, returns new head and plan_sha256; new draft always clears prior review.
- `status --head H`: exact latest assessment rows, minutes, covered objectives, findings and review state.
- `compare --head H`: adjacent draft change: added/removed/retained absolute-position-changed activity IDs, before/after minutes and findings. Position changes may result from insertion or removal.
- `review ready|hold --plan-pin SHA256 --head H`: one explicit decision per exact latest draft. Ready only when no findings, hold always possible. This is a local operator state, not authenticated educator approval. If a decision needs revision, submit new draft explicitly.
- `export learner|teacher ABSENT_ZIP --head H`: requires complete, explicitly ready latest draft; separate editions with no overwrite.
- `verify learner|teacher ZIP --head H`: read-only byte-exact rebuild for chosen edition. Altered bytes, wrong edition, stale revision or unready draft held.
- Valid operations return JSON plus credit and exit 0. Validation, stale pin, invalid review, unready export or occupied destination exit 2 with stderr. A draft with findings is a valid inspectable result, not a failure code.

## Output, privacy and persistence
Each edition ZIP contains exactly its HTML, JSON and SHA256SUMS covering both payloads. Both include title, ordered prompts, objective labels and minutes. JSON includes source hash and exact draft/head pins, not source bytes. Teacher output additionally includes answers and facilitator notes; learner output is generated separately without these fields. As authored prompts and labels may themselves contain answers, source author is responsible for content; this is field-level edition separation, not encryption or security against a user with the database or original source package. Do not include any personal/private data in any fields. HTML is static, escaped content, no scripts/external assets. No automatic print or external share.

SQLite DB retains exact source curriculum including answers, exact selection bytes and review events. POSIX init requests mode 0600; keep the workspace in trusted private storage. Preserve independent trusted latest head and consistent backups (copy only with all writers exited, or use proper SQLite backup API). Chain replay detects edits/truncation relative to that independent head, not an adversary changing both DB and trusted pin. No automatic migration, encryption, external signatures, account management or repair system.

## Troubleshooting
Wrong source or selection digest: inspect independently pinned exact bytes. Wrong head: retrieve last successful receipt, do not invent or reset. Findings: inspect exact dependency/coverage/budget; author a different ordered selection and submit explicit revision. Wrong plan pin: use status for latest exact draft hash; do not carry old readiness across revisions. Occupied destination: choose fresh output. If storage fails mid-output, abandon that new incomplete file and verify fresh export. Changed or wrong edition: treat as unverified, reproduce from correct pinned workspace. Malformed ledger: restore separately retained consistent trusted backup; no mutation or automatic repair attempted.

## Qualification, versions and rights
Four native tests from clean extraction cover explicit held-to-ready-to-revised plan, 30-minute and 26-minute variants, required objective and prerequisite checks, teacher/learner field separation, exact manifest and reproducible output, wrong edition and stale draft, no overwrite, corrupt packet, invalid schema/cycle/boolean/unknown/duplicate selection, two simultaneous stale writers and edited/truncated history. Independent reference evaluates all 325 nonempty permutations of five fictional authored cards against simple exact coverage, order and budget criteria. No actual student outcomes, model inference/training, licensed educational curriculum copied or provider operation. The original LessonWeave v0.1.0 remains independent and unchanged. This version is initial bounded offline Planner v0.1.0. See exact PROVENANCE.md and license files.
