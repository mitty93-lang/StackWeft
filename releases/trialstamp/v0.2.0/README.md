# TrialStamp Studio v0.2.0
Local experiment tracking and reviewed model-version registry

**Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC**

StackWeft SW-06-03 Experiment tracking; named market offering SWO-0005 MLflow. This is a functional single-user local experiment workspace with immutable parameters, metric histories, tags, exact JSON model artifact storage, native TrialStamp comparable-score evidence, version registry and revision-guarded alias changes. It does not fetch, load, execute or deploy user-supplied model code. Original TrialStamp v0.1.0 remains preserved byte-for-byte as the nested original ZIP and extracted legacy source.

## Start
Python 3.10+ (standard library only), no service account or API keys. Unpack into a dedicated directory:
```sh
python studio.py --db workspace.sqlite serve
```
Open http://127.0.0.1:8791. Use **New experiment**, **Start run**, and **Log parameters, tags, metric history**. Every update takes the run revision displayed on the left. Select a local JSON model artifact; the browser base64-encodes exact bytes without uploading outside the local process. Store a TrialStamp evidence receipt with the artifact and run, then finish the run. Register an exact model version only from a finished, verified-receipt run, and assign an alias using expected alias revision 0 on creation and its displayed revision thereafter. Choose two runs and comparable receipt names to verify and compare. Search by run name. Export each experiment as a ZIP with metadata, metric CSV, local JSON artifacts and SHA256SUMS. Stop all writers before making a DB backup.

## First-run actual dataset demonstration
Click **Import archived forest-area demo** on a fresh DB. This creates two runs based on the actual prior TrialStamp frozen weights and held-out measurements. It does not claim to rerun training. Both model variants use the same 134 historical held-out forest-area records; their original receipt and exact weight hash are verified. Median log-MAE 1.20423749, ridge log-MAE 1.200935, gap −0.00330249. Registry versions 1 and 2 and an explicit alias are created. Try Compare with left run 1 and right run 2, receipt name heldout. Alternate incompatible contracts reject.

For CLI, prepare an empty JSON object file demo.json:
```sh
python studio.py --db cli.sqlite action demo demo.json
python studio.py --db cli.sqlite action snapshot demo.json
python studio.py --db cli.sqlite export 1 experiment.zip
```
Use a fresh DB for the demo, and choose a new output path for every export. Each action accepts a JSON object containing the keyword arguments documented in the form labels and below. Example compare.json:
```json
{"left":1,"left_receipt":"heldout","right":2,"right_receipt":"heldout"}
```
```sh
python studio.py --db cli.sqlite action compare compare.json
```
For manual workflows use action experiment {name,description}, start {experiment,name}, log {run,revision,params,metrics,tags}, evidence {run,revision,name,artifact,receipt}, finish {run,revision,status}, register {model,run,receipt}, alias {model,alias,version,expected_revision}, snapshot {search}. Metric elements have key, step, value. Artifact action accepts {run,revision,name,encoded} where encoded is base64, or use `python studio.py --db cli.sqlite add-artifact RUN REVISION model.json`. Artifact name must be a simple .json name; no pickle or executable formats accepted. Exact receipts are created with the original native `legacy/trialstamp.py record WEIGHTS MEASUREMENT OUTPUT`. Any externally submitted scores, receipts and dataset identity claims are declarations; a checksum proves consistency, not source identity or that training really occurred.

## Supported market coverage
| Core workflow (MLflow official documentation) | TrialStamp Studio |
|---|---|
| Experiments and runs | Local persistent named experiments and start/end status |
| Parameter logging | JSON values, immutable key values within each active run |
| Metric series | Numeric metrics and unique step history |
| Tags and filters | Tag logging, run name search |
| Artifact store | Immutable bounded exact local JSON bytes, SHA256 |
| Model lineage and versions | Exact artifact and original verified receipt, finished run required |
| Aliases | Revision-checked explicit alias mapping and audited prior version |
| Compare | Native receipt comparison with identical dataset/cohort, metric/unit/direction/rows |
| Data portability | Per-experiment ZIP, metadata/metrics/artifact manifest; not MLflow API format |
| Browser UI and CLI | Local HTML form and CLI action file interface |
| Other features | No remote/cloud storage, collaboration/auth, model serving, autologging, traces/UI chart parity or MLflow protocol compatibility |

Reference documentation: https://mlflow.org/docs/latest/ml/tracking/ and https://mlflow.org/docs/latest/ml/model-registry/workflow/ . Original implementation created independently. No MLflow source copied. Named catalogue row SWO-0005 maps SW-06-03 and SW-12-02; this edition covers experiment tracking, not full tracing/logging parity.

## Architecture
Browser forms (same-origin token, loopback only) or CLI → input validation → single SQLite transaction → runs / params / metric history / artifacts → native receipt verification → version/alias registry → read-snapshot export. Stale revisions reject rather than overwrite. Terminal runs cannot be altered. Registry aliases are metadata, not deployment. No unsafe model execution, remote network access, credential collection or personal surveillance. Trusted single-user local scope. Data supplied by the operator may be private; database and exported artifacts remain local and must be handled appropriately.

## Rights and verification
New v0.2.0 first-party work under LicenseRef-NULLIFY-Attribution-1.0. Original code and UCI dataset rights stay with their original licenses. Original nested ZIP SHA256 563ab7998d62677666fcb8a869d21c7194de60291c511a294782c4c90bd76f0b. UCI Forest Fires data: Paulo Cortez and Aníbal de Jesus Raimundo Morais (2007), DOI https://doi.org/10.24432/C5D88D, CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ ; no full raw dataset redistributed. Legacy source, attribution, NOTICE and provenance preserved.

Run `python -m unittest -v` for integrated tests (including browser HTTP routes and native CLI). Run `cd legacy && python -m unittest -v` for original tests. Browser JavaScript syntax verified; actual visual browser execution depends on installed browser. No production deployment claims. Rebuild exact source package using `python package_release.py NEW.zip` (fixed manifest verification, exclusive creation).

## Intended users and practical operation

For a researcher comparing model experiments, a reviewer maintaining an exact version registry, or a local team handing off the same experiment with its evidence, Studio connects run bookkeeping, immutable artifact storage and score comparison. A run is a record of an experiment; Studio does not conduct training. A model version means the stored JSON artifact passed the receipt checks and the operator registered a finished run. A reviewed alias is a label chosen by the operator, not an approval by a third party or a deployed model. The archived exercise is suitable for learning the workflow without producing or acquiring new weights.

## System and data flow

```text
 local browser (127.0.0.1) or local CLI
              |
      decode + validate arguments
              |
      transaction / run revision checks
              |
    experiments --> runs --> parameters / tags / metric history
                       |               |
                       +--> artifact (exact JSON bytes and SHA-256)
                       +--> evidence (verified receipt / artifact binding)
                                   |
             finished run --> model version --> reviewed alias (CAS)
                                   |
          receipt comparisons / read-snapshot experiment ZIP
```

- studio.py contains the local server, validation, transaction and registry implementation. app.js reads a selected JSON file into base64; style.css renders the local forms. No uploaded artifact is executed.
- legacy/trialstamp.py verifies the original measurement and its artifact hash and compares equal evaluation contracts. The historical benchmark trainer, original tests and tiny archived measured example remain under legacy/ with their original terms.
- package_release.py rebuilds only the exact approved files listed in SHA256SUMS. No local workspace database, newly added data, or private artifacts are included.

SQLite data model:

- experiments(id, unique name, description, created). runs(id, experiment FK, name, status, created, ended, revision).
- params(run,key,value JSON) is immutable per key; tags(run,key,value) allows an update; metrics(run,key,step,value) is unique by run/key/step.
- artifacts(run,name,sha256,data) stores exact original JSON bytes; receipts(run,name,artifact,body) stores the signed-by-hash consistency record, not a digital signature.
- versions(model,version,run,artifact,sha256,created) records the selected artifact from a finished run; aliases(model,alias,version,revision) points at a known version.
- events(id,kind,entity,detail,created) records local operations including the previous alias target. The event table is internal; the experiment export includes current selected registry state, not the entire audit log. Time fields are local process UTC observation timestamps.

Mutating operations use an immediate SQLite transaction; stale or conflicting updates hold, and failed log batches roll back together. Reopen the same DB to continue; a different DB path creates a different workspace. There is no automatic deletion, archived-run import or migration API.

## Installation and preflight

Use a writable, private folder. Extract the ZIP and run these commands from the extracted directory. Python 3.10 or newer, standard library with sqlite3, is the supported target. There is no pip requirement for Studio; the historical legacy benchmark reproduction has its own documented upstream requirements and is not required for the archived demonstration.

```sh
python --version
python -c "import sqlite3,hashlib,json; print(sqlite3.sqlite_version)"
python studio.py --help
python -B -m unittest -v
sha256sum -c SHA256SUMS
```

On Windows replace python by py -3 as appropriate. If sha256sum is absent, use:

```sh
python -c "import hashlib,pathlib; p=pathlib.Path; assert all(hashlib.sha256(p(n).read_bytes()).hexdigest()==h for h,n in (line.split('  ',1) for line in p('SHA256SUMS').read_text().splitlines())); print('manifest OK')"
```

To use the web workspace, run `python studio.py --db workspace.sqlite serve --port 8791` and open the numeric http://127.0.0.1:8791 address printed by the process. Port 0 selects a free local port. Do not proxy it externally. Press Ctrl+C in the serving terminal to stop. The program expects the numeric loopback host and matching origin on form submissions. The form token is renewed at restart; refreshing the page gets its current value.

## Full command and action reference

All commands accept global --db PATH before the subcommand (default trialstamp.sqlite). Use --help on the main or child parser.

- serve [--port N]: start the local HTTP UI; prints credit and URL.
- action NAME FILE: load a JSON object (no more than 16 MiB), run an action, emit one JSON result to stdout. A file containing {} is appropriate for demo or snapshot without filters.
- add-artifact RUN REVISION FILE: read one <=8 MiB JSON file and use its basename as artifact name; emit the updated run revision.
- export EXPERIMENT FILE: export a single experiment to a new ZIP path; emit bytes and SHA-256. Existing paths are refused.
- package_release.py NEW.zip: build an exclusive new approved source archive using the included exact manifest (not the database).

The action file accepts exactly the keyword arguments for the selected action. Omitted optional fields use defaults.

| Action | Required fields and optional fields | JSON result |
| --- | --- | --- |
| experiment | name, optional description | numeric experiment ID |
| start | experiment numeric ID, name | numeric run ID |
| log | run, revision; optional params object, metrics array, tags object; at least one nonempty | new revision |
| artifact | run, revision, name, encoded base64 text | new revision |
| evidence | run, revision, name, artifact (existing artifact name), receipt object | new revision |
| finish | run, revision, optional status (finished, failed, canceled) | new revision |
| compare | left, left_receipt, right, right_receipt | native comparison object |
| register | model key, run, receipt name (finished run) | numeric model version |
| alias | model key, alias key, numeric version, expected_revision | new alias revision |
| snapshot | optional search string (case-insensitive run-name substring) | experiments, matching runs, registry versions and aliases |
| demo | {} on a fresh database | imported experiment ID |

IDs, versions and revisions are integers, positive IDs/version, revisions nonnegative. New runs have revision 0. New aliases require expected_revision 0 and return 1; subsequent changes require the currently displayed alias revision. Run revision is independent of alias revision. Failed/canceled/finished runs are terminal and cannot be logged into; only finished runs with a reverified artifact receipt can be registered. A successfully registered duplicate run is another version, not a deduplicated import.

Names and descriptions are printable text: experiment and run names 1–120 characters, optional experiment description up to 2,000. Keys match [A-Za-z0-9][A-Za-z0-9_.-]{0,95}, including model keys, aliases, parameter/metric/tag keys and artifact/receipt names. Artifacts require a .json suffix and a decoded JSON object or array, with finite numerics and exact original bytes retained. Each artifact <=8 MiB, no pickle, executable model graph or binary archive. A log may contain at most 1,000 parameter keys, 1,000 tag keys and 10,000 metric elements. Each parameter's canonical wrapped JSON text <=4,096 characters; tag values are printable 1–4,096 characters. A metric has exactly key, step, value; step integer from 0 to 1,000,000,000, value finite int/float in [-1e100,1e100]. Metric step duplicates reject rather than overwrite. A repeat parameter with exactly identical serialized value is allowed; a changed value rejects.

The original native receipt requires the measurement's dataset/cohort SHA-256, held-out row count, metric, unit, direction, recipe and measured value plus artifact and receipt SHA-256. Create it using legacy/trialstamp.py record WEIGHTS MEASUREMENT OUTPUT; verify with legacy/trialstamp.py verify RECEIPT WEIGHTS; compare with legacy/trialstamp.py compare RECEIPT_A RECEIPT_B. See legacy/README.md for original syntax and original test. Compare does not train or reevaluate the recorded results; it checks matching evaluation contracts before calculating the difference.

Successful commands normally exit 0. Handled input, conflict and filesystem errors exit 2 and write the reason to stderr; unexpected SQLite/system errors may raise an exception/traceback. HTTP malformed requests return 400, conflicting writes 409, unknown routes 404. Do not treat an unsuccessful command as a completed write.

## Step-by-step manual and archived workflows

In the browser, create an experiment, note its numeric ID, then start a run within it. The run starts at revision 0. Use Log to save parameters, the current metric step and tags, then reload/read its new revision. Use Store exact JSON bytes to select a JSON file or paste base64 of its exact bytes; the file name must match the artifact name in the form. Attach the native receipt JSON using the current revision and artifact name. Finish the run. Register the model using the run/receipt; set or update the alias explicitly. Compare two compatible receipts or select only the matching run name in Search. Export from the experiment list to retain a copy of the current run and registry snapshot.

For repeatable CLI practice, create one small JSON file per step. In a new workspace, first run:

```sh
python studio.py --db cli.sqlite action demo demo.json
python studio.py --db cli.sqlite action snapshot demo.json
python studio.py --db cli.sqlite action compare compare.json
python studio.py --db cli.sqlite export 1 forest-experiment.zip
```

demo.json is {}; compare.json was shown above. The exact archived comparison contains the two native receipt measurements: rows 134, lower-is-better MAE in log1p(hectares), median 1.20423749 and ridge 1.200935, right_minus_left -0.00330249. This is the frozen prior experiment: the other native raw-area measure ranks the median better (17.8611194 vs 17.90093516 hectares). Never mix those two contracts or present the log metric as raw hectares.

An independent new manual run:

1. experiment.json: {"name":"Review run","description":"synthetic local exercise"}; action experiment (new empty DB returns 1).
2. start.json: {"experiment":1,"name":"trial-a"}; action start (returns 1).
3. log.json: {"run":1,"revision":0,"params":{"recipe":"fixed"},"metrics":[{"key":"loss","step":0,"value":0.5}],"tags":{"stage":"review"}}; action log (returns 1).
4. From the extracted folder, run `python studio.py --db manual.sqlite add-artifact 1 1 legacy/verified-run/weights.json` (returns 2).
5. Create attach.json with an object containing run:1, revision:2, name:"heldout", artifact:"weights.json", receipt: the complete contents of legacy/verified-run/ridge-receipt.json. For example, use Python:

```sh
python -c "import json,pathlib; p=pathlib.Path; p('attach.json').write_text(json.dumps(dict(run=1,revision=2,name='heldout',artifact='weights.json',receipt=json.loads(p('legacy/verified-run/ridge-receipt.json').read_text()))))"
```

6. action evidence attach.json returns 3; finish.json {"run":1,"revision":3,"status":"finished"} via action finish returns 4.
7. register.json {"model":"my-model","run":1,"receipt":"heldout"} via action register returns 1; alias.json {"model":"my-model","alias":"reviewed","version":1,"expected_revision":0} via action alias returns 1.

For every action in this manual example prefix it with `python studio.py --db manual.sqlite action`. Use a new path for the manual DB and JSON fixtures. The archived receipt establishes the artifact's recorded comparison contract, not that the new bookkeeping run itself performed training. The exported ZIP contains experiment.json (experiment, runs, versions, aliases, attribution), metrics.csv (run,metric,step,value), artifacts/RUN/NAME and SHA256SUMS. This is a portable review snapshot, not an import-compatible MLflow artifact or an exhaustive backup of all workspace events.

## Troubleshooting, limits, privacy and recovery

- Stale run revision or alias revision: refresh the browser or obtain a new snapshot, inspect the current values and decide whether the requested change remains appropriate. Do not blindly retry.
- Missing receipt or hash mismatch: use the exact original artifact and its corresponding native receipt. A mismatch is not fixed by editing a digest. A receipt does not authenticate source ownership or authorship.
- Duplicate metric step, artifact or receipt name: use a new step/name where intentional. Immutable parameter values need a separate run to represent a changed trial.
- Invalid JSON or too-large input: inspect file syntax, precise argument fields, and caps above. Export cannot overwrite a file. A malformed file is not imported.
- Database locked or unable to open: check the local folder and permissions, close other writers, and use the intended DB. Stop the server before copying a closed database. If the expected demo exists, use another DB for demonstration; demo is not a merge operation.
- Browser not reachable: check the server terminal, numeric 127.0.0.1 URL, and port occupancy; start with --port 0 if needed. Do not open to LAN/cloud. If token or origin rejects, load the local page after restart and check the exact host. This is a trusted single-user workspace, not a multi-user authenticated service.
- Browser file picker only stores the selected local JSON bytes and does not execute them. If JavaScript is unavailable, use the equivalent CLI add-artifact. No browser rendering, accessibility conformance or concurrent multi-user stress claim has been qualified.

Treat DB, exported receipts, metadata and artifacts as confidential when applicable. No credentials or private data are needed for the bundled fictional/historical demo. SQLite is plaintext local persistence, not encryption or a tamper-proof audit system. A backup is the complete SQLite file, taken with writers stopped, or a private SQLite backup using its standard-library backup API. Use a new path owned by you, e.g. backup.sqlite. Retain the versioned package beside the backup. On recovery, start with a separate copy of the backup, inspect snapshot state and export a fresh report. Export ZIPs do not contain the complete events table and are not a replacement for the database.

## Version lineage and reproducibility

The original TrialStamp 0.1.0 canonical ZIP is preserved at https://github.com/mitty93-lang/StackWeft/blob/83752e198a53217c213e25b268887b0d64a7f669/releases/trialstamp/StackWeft-trialstamp-v0.1.0.zip, Git blob 6c2dd6f0d148eb554bf05362dfc6ae5aca98aedb, and SHA-256 563ab7998d62677666fcb8a869d21c7194de60291c511a294782c4c90bd76f0b. Its original MIT and UCI CC BY notices are retained inside legacy and the nested exact ZIP. Version 0.2.0 adds the local persistent Studio wrapper without changing the legacy native receipt contract. No future database migration or interchange is promised.

Qualification: run the integrated suite and the original legacy suite as described above, then recreate a named new archive using package_release.py; verify SHA256SUMS from the extracted archive and reproduce the archived two-run demonstration in a new private database. The browser route tests use real local HTTP requests including the form token, and the native receipt tests include the measured historical example. They do not demonstrate live training, modern wildfire forecasting, MLflow execution parity, or graphical browser qualification. Keep the Synthicsoft attribution license and all original third-party notices with their respective files.
