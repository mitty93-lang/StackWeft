# SuiteMill Studio v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. First-party local software under the complete bundled attribution license; prior SuiteMill MIT terms preserved.

## Purpose and users
Local test engineers and classroom demonstration authors can use the Studio to define a numeric test campaign before seeing its results, retain one baseline and named candidate output sets, detect case regressions and per-group error increases even when all individual aggregate suite gates pass, and hand off an independently reproducible report. All numeric outputs are supplied locally by the user. The Studio never invokes a model or arbitrary executable, trains weights, sends a request, makes a deployment decision, or attests to the actual producer of a prediction.

Catalogue SW-13-05 Test management platforms, domain Evaluation, verification and assurance. SWO-0067 Braintrust Evaluation Experiments is the named market reference. This version covers a single-workstation, offline numeric test campaign subset, not a hosted service or vendor parity. No high-stakes use or actual laboratory evaluation is represented. Included fixtures are fictional counters.

## Installation, dependencies and design
Python 3.10+ (standard SQLite, JSON, decimal, CSV and ZIP). No dependencies, accounts or network. Extract the ZIP; verify all payloads using `python -B package.py --verify`. Run `python -B test_studio.py` to exercise actual isolated CLI subprocess workflows. Keep the DB in a trusted local directory.

```
Pinned inputs + numeric suite (exact case IDs / groups / limits)
           + fixed campaign plan (named baseline/candidates and delta limits)
                 -> SQLite linked event ledger -> external head
Caller-supplied exact prediction files -> original SuiteMill run evaluator
                 -> paired case and group regression classification
                 -> full candidate matrix, CSV, HTML, JSON receipt
                 -> exact packet replay from retained workspace/head
```
SuiteMill v0.1.0 computes case absolute errors, tolerance pass/fail and per-group minimum support, required pass fraction and mean absolute error limits. Studio retains those exact native outcomes, then tests an independent predeclared regression policy. Replaying the entire local event history revalidates source bytes and recomputes every run; moderate local campaign size only. SQLite write transactions serialize updates, using current externally retained head as an optimistic transaction pin. This is integrity checking, not digital signatures or external identity authentication.

## Quickstart: fictional campaign
From clean extraction (POSIX shell):
```sh
DB=fictional.sqlite
python -B studio.py --db "$DB" init fixtures/plan.json fixtures/suite.json fixtures/inputs.json --plan-pin 1dee640fd59a409c4a608641e55759d9981b36895b511fb7852295d7adc47717 --suite-pin 0c629091a8e95221b18cfb6af6b14b79a19e02b44669d031aa0568b8ec44c4b8 --inputs-pin 70bf89955ca1482907ef4d911c21f2a96176679140d526380fa6645267143277
# Copy the exact head returned by init:
HEAD=REPLACE_WITH_PRINTED_HEAD
python -B studio.py --db "$DB" record baseline fixtures/baseline.json --pin fba2b92ec0505e1c1941d61603d0b46427dc72b62505248e5bbb04fd4f087443 --head "$HEAD"
# Replace HEAD with the latest printed head after each record:
HEAD=REPLACE_WITH_NEW_HEAD
python -B studio.py --db "$DB" record swap fixtures/swap.json --pin 0a619896f456f1f730fed4d9f45f3b146828931df019a054e54354b3a18a0116 --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B studio.py --db "$DB" compare swap --head "$HEAD"
python -B studio.py --db "$DB" record better fixtures/better.json --pin ffa31ed775ee4245464c860945b73f04fa57f19aace40f60c2f861cdf073a47e --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B studio.py --db "$DB" record drift fixtures/drift.json --pin 84ff26de717c0b290c1ffb8e8b5398d87ec75c5daf02082cdc9a5f86e0d02ea2 --head "$HEAD"
HEAD=REPLACE_WITH_NEW_HEAD
python -B studio.py --db "$DB" status --head "$HEAD"
python -B studio.py --db "$DB" export campaign.zip --head "$HEAD"
python -B studio.py --db "$DB" verify campaign.zip --head "$HEAD"
```
All four supplied fixtures pass absolute native suite criteria. Swap changes one passing case into failure and recovers a different case: same aggregate budget, but comparison gate holds because max_new_failures is zero. Better passes comparison, including exact group-b MAE delta boundary +0.25. Drift adds no newly failing case but holds because group b MAE increases +0.5, over allowed +0.25. All four results and the twelve aligned comparison rows are retained. Failed or held results are never filtered out.

## Source contracts and configuration
Three init files must be pinned independently, with plan linking the exact input and suite SHA-256. Example fixture shape:
```json
{"cases":[{"id":"one","fixture":"Fictional counter one"}]}
```
Each input row has exactly id and printable fixture description (up to 300 characters); distinct case IDs. Use only non-sensitive authorized fictional inputs. Suite uses exact upstream schema `suitemill.suite.v1` with suite_id, input_sha256, cases list of id/group/expected/tolerance, and requirements map of group to minimum_cases, required_pass_fraction and mae_limit. Every case must appear in the input fixture and vice versa. Each file is at most 2 MB; max 5,000 cases and up to 100 groups. Use strict finite numbers, not booleans. The included suite/inputs are complete literal examples.

Plan schema `suitemill.studio.v1` with exactly baseline label, candidates list (1–12 distinct labels), suite_sha256, input_sha256, max_new_failures (nonnegative integer) and max_group_mae_increase object containing an explicit nonnegative finite maximum for each native suite group. Labels are lowercase ASCII letter-leading identifiers of at most 64 characters. Plan limits must be established before import; no in-place revision is allowed. Start a new workspace to change campaign criteria.

Prediction files use exact upstream `suitemill.predictions.v1` with attribution (printable, 1–200 chars), input_sha256, weights_sha256 and records list of id/prediction. `weights_sha256` is a caller-supplied source/provenance token in the original format; Studio neither loads nor verifies weights. Fictional example producer tokens are digests of run labels, explicitly not weight receipts. Every case must be supplied exactly once; numeric predictions finite within original numeric bound. Duplicate keys, case IDs, extra fields and malformed records are held. Original native function runs against an ephemeral zero-valued dummy only to validate shape at init; it is not recorded as observed evidence.

## Native CLI reference
All commands use `studio.py --db PATH COMMAND`.
- `init PLAN SUITE INPUTS --plan-pin SHA --suite-pin SHA --inputs-pin SHA`: creates absent database, returns exact head.
- `record LABEL PREDICTIONS --pin SHA --head H`: validates exact bytes, evaluates native suite and appends one named result; each name accepted once. Failed suite remains recorded.
- `status --head H`: every planned run as missing/pass/fail and each available comparison result.
- `compare CANDIDATE --head H`: exact baseline and candidate must exist; returns every aligned case and group difference. Case states new-failure/recovered/still-pass/still-fail. Group changes use decimal differences of original reported MAE values. Hold if baseline failed, candidate failed, max newly failing cases exceeded, or any group delta exceeds plan threshold; no automatic approval or deployment action.
- `export ABSENT_ZIP --head H`: refuses incomplete campaign or existing destination, writes all comparisons including holds.
- `verify ZIP --head H`: recomputes deterministic report bytes from exact retained state; does not modify state.
- Successful operations return JSON (including gate holds as evidence) and exit 0. Malformed/stale/missing/conflicting inputs and unavailable results return diagnostic stderr and exit 2. A gate hold is a valid result, not a command failure; read the JSON gate and reasons.

## Outputs and native workflow
The four-member report contains comparisons.csv (one row per candidate and case), review.html (static accessible-header table, no scripts or remote dependencies), receipt.json (plan, native exact run receipts, group deltas/case transitions, complete overview and head), SHA256SUMS covering all three payloads. Open HTML locally or print manually. No printing is initiated by Studio. Source inputs and raw prediction files are not copied to the report; the DB retains exact supplied input and prediction bytes, so keep that database private. A new output path is required for repeat export. If the storage write itself fails, discard that incomplete new file after checking it and create a fresh absent output.

## Persistence, versioning and troubleshooting
POSIX init uses 0600 file mode; preserve the DB and independently retained latest head digest. Copy backups only when CLI processes have exited and no writers are active, or use a consistent SQLite backup. Replaying at the expected head detects tampered or truncated history relative to a trusted independent pin. It does not protect against someone who controls both the DB and saved pin. Stale head: retrieve the exact latest returned head; do not manufacture or reset it. Wrong predictions: preserve source and failed evidence; a new workspace with a fresh plan is the deliberate correction path. Missing case/run: complete planned records before packet export. Occupied path or changed output: use a separate absent path; verification never replaces another file. No automatic migration from another product/database or repair of corrupted state.

## Qualification, licensing and release history
Six clean native subprocess tests cover the complete fictional four-run campaign and exact twelve-row output, independent literal tolerance and group-delta results including exact threshold, baseline failure and absolute candidate failure, missing/duplicate/boolean/nonfinite/wrong-source prediction values, invalid pinned plan and group criteria, simultaneous same-head writer race, duplicate record rejection, chain truncation/edit, byte-identical export and manifest verification, no overwrite, and altered ZIP rejection. Results are software behavior on authored inputs, not model-quality or industry-performance evidence.

The original SuiteMill v0.1.0 remains independent and unchanged (exact source included, historical MIT terms). The Studio is a new bounded local user workflow, version 0.1.0. No prior data or weights copied, training executed, or third-party rights modified. See PROVENANCE.md and complete licenses.
