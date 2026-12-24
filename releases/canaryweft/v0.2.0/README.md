# CanaryWeft Review Studio v0.2.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

## Purpose and audience

CanaryWeft Review Studio is an offline regression-evidence review application for data analysts, ML evaluation staff, and teaching teams comparing two sets of already-recorded predictions on the same measured cases. It records explicit evaluation policies before comparison, checks every observed segment and all required segments, preserves source and policy fingerprints, and produces independently replayable evidence. It extends the original CanaryWeft tool (StackWeft SW-13-06 Regression and canary evaluation) in the catalog category of SWO-0068 CI/CD Evaluation (official reference https://www.promptfoo.dev/docs/integrations/ci-cd/). This local application is a numeric reviewed evidence workflow; it does not provide Promptfoo's CI infrastructure, LLM evaluation, automatic model deployment, model loading, operational equipment control, significance testing or online intervention.

## Main features and architecture

An explicitly pinned CSV archive enters a local SQLite store of original bytes. Its schema and values are validated by the unchanged native regression gate. Separately, an analyst saves a named immutable policy with an allowed decimal increase in mean absolute error (MAE), minimum observations, required segment names and a declared common unit. The native gate assesses overall and per-segment MAE; Studio additionally blocks a missing required segment, addressing the historical tool's stated limitation. The application binds exact policy and input hashes to the computed report and native engine hash, and stores an immutable content-addressed run. Review reopens and verifies the source, policy and native result; Compare contrasts two distinct policies on the same exact source only. Export writes a fresh deterministic archive of the exact source bytes, run record, readable local HTML, and hashes. Verify replays the native computation without the database and checks exact canonical result and rendered bytes.

Data flow: paired CSV + exact hash -> local source store -> immutable named policy + digest -> native MAE gate -> missing-required-segment gate -> saved run -> review / compare / export -> independent replay. A pass means only that the numerical criteria in the supplied policy are met by the included paired data. A hold is a completed assessment, not an invalid input; neither status constitutes release authority or a physical safety judgment.

## Installation and preflight

Python 3.10+ with standard-library SQLite. Extract into a fresh local directory; no other packages or network required. Run:

    python --version
    python -c "import sqlite3; print(sqlite3.sqlite_version)"
    python studio.py --help
    sha256sum -c SHA256SUMS
    python -B test_studio.py
    (cd legacy && python -B -m unittest -v test_regression_gate)

Windows: use py -3 and Get-FileHash -Algorithm SHA256 for file digests, and change into legacy before its test command. Keep the separately supplied ZIP checksum as your distribution pin; checksums are not signatures.

## Input schema and policy configuration

CSV is UTF-8 with exact header case_id,segment,observed,baseline,candidate. Each unique case ID and nonempty segment must be trimmed, up to 200 characters, without control characters. Values are finite base-10 decimal strings of at most 30 characters with bounded magnitude and exponent, using the original native contract. All numeric quantities must share the same declared unit. Input size at most 32,000,000 bytes, 250,000 rows, 1,000 observed segments. No models or predictions are generated. The user is responsible for correct joins and accurate source labels; duplicate case IDs are rejected.

Policy JSON fields are exactly:

    {"max_mae_increase":"0","min_cases":30,"required_segments":["under-15C","15-to-25C","25C-and-up"],"unit":"MW"}

max_mae_increase must be a nonnegative decimal string. min_cases is an integer 1–250000 (not Boolean). required_segments is an explicit nonempty list of unique trimmed segment strings, case-sensitive, at most 1000. unit is a human-readable nonempty declaration up to 80 characters; no conversion or unit validation against source values is done. The minimum applies to each observed segment and the overall count; every observed segment must pass even if not listed as required. Missing required segments always hold. Policy IDs are 1–100 ASCII letters, digits, dot, hyphen, underscore, starting with alphanumeric.

## Complete user workflow and CLI

Every database action uses python studio.py --db review.sqlite action ACTION ARGS.json. All examples below are JSON objects; save each in a new text file and substitute exact returned pins.

1. Compute the supplied archive digest:
    
    python -c "from pathlib import Path;import hashlib;print(hashlib.sha256(Path('legacy/paired-holdout.csv').read_bytes()).hexdigest())"

   ingest: {"file":"legacy/paired-holdout.csv","expected_sha256":"REPLACE"}

2. Save the explicit policy:

   save_policy: {"name":"evaluation-v1","settings":{"max_mae_increase":"0","min_cases":30,"required_segments":["under-15C","15-to-25C","25C-and-up"],"unit":"MW"}}

   Returns policy_sha256. Reusing a name for changed content is rejected; use a distinct policy name for revisions.

3. Run:

   run: {"name":"evaluation-v1","policy_sha256":"REPLACE","source_sha256":"REPLACE"}

   Returns run_id and result. Identical policy/name and source replay is idempotent. For the archived fixture, 1,968 measurements give baseline MAE 3.677721988… and candidate MAE 3.152621221… MW, delta -0.525100767… MW. All observed three groups (767, 545, 656 cases) meet the policy. 769 individual cases have a higher candidate absolute error despite the aggregate improvement; the gate is not an individual guarantee. The saved native report preserves full decimal precision.

4. list: {} returns policy names/hash, source pins, run IDs. review: {"run_id":"REPLACE"} validates and prints the exact saved run. Create a distinct policy named evaluation-v2 with a fourth deliberately absent required segment, then execute it on the same source. The native metrics still pass; Studio holds solely because the declared required segment is missing. This demonstrates a policy review rather than a change in model.

5. compare: {"left":"RUN1","right":"RUN2"} requires distinct run IDs on identical source bytes, displays both policies, decisions, missing required segments. It does not compare different datasets as a relative quality claim.

6. export: {"run_id":"REPLACE","output":"run-evidence.zip"} exclusively creates a fresh path; no overwrite. The archive contains paired.csv (exact original source bytes), run.json (policy, source, engine hash and native result), report.html and SHA256SUMS.

7. Verify without a database:
    
    python studio.py verify run-evidence.zip

   Returns exact run ID and decision. A valid held run is verifiable. Check the printed run ID against your independently retained trusted value; verification establishes internal reproducibility, not external origin or identity.

All successful actions return JSON with exit code 0, including a computed hold. Invalid source, malformed data, pin mismatch, conflicting policy, cross-source comparison or existing output exits 2. Native standalone legacy gate returns 1 for a valid numerical hold; Studio retains that status in its structured decision instead of using it as an execution error.

## Interactive local interface

Run python studio.py --db review.sqlite serve --port 8794 and visit the printed numeric 127.0.0.1 URL. Root page shows inventory; forms provide editable JSON examples for each action. Begin with save_policy or ingest, then copy returned digests into Run, Review, Compare and Export forms. Stop with Ctrl+C. The server and CLI share persistent data. Local form posts require exact numeric host, origin, token and strict JSON keys; errors give generic HTTP 400. No uploads, third-party access or public binding. This is a trusted single-user workstation application, not a multi-tenant or remotely exposed service. Test uses actual HTTP exchanges; no graphical-browser qualification is claimed.

## Storage and recovery

--db selects the SQLite file (default canaryweft.sqlite). Keep the database and evidence in a trusted local directory, because exact inputs, predictions and reports are not encrypted or anonymized. No external send or telemetry. Source/record integrity is checked again on reopen; input and results are not silently rebuilt under a different hash. Stop all commands before making a filesystem backup; use SQLite's backup facility for a live backup. Restore a copy into a fresh local path, then list and review. No automatic ZIP import, production registry or remote update. Keep independently trusted hashes; a privileged filesystem user can change files and application code. An export contains the full paired source; do not distribute confidential sources. A source or subset may require additional redistribution rights. No clinical/industrial apparatus claim.

## Troubleshooting and limits

If input is rejected, inspect the exact header and unique IDs, supported decimal values and file digest. A missing required segment indicates missing coverage in this archive, not a measured regression. A reported regression means this specified numeric gate did not pass, not a causal or statistical inference. For a changed policy select a new name, do not weaken it merely to relabel a result. If comparison rejects differing source bytes, separate the evaluations. If an archive is corrupt, retain it and restore a verified copy. If the output path exists, choose another. If port is occupied, use --port 0 to assign a free loopback port. The engine reloads bounded source inputs for reproducible review and comparisons; this may be expensive for large datasets. No inference/scoring/runtime/production qualification.

## Reproducibility and rights

The integrated clean test uses the exact archived 1,968 observations and predictions, compares the native original report byte-semantically and independently recomputes the mean delta via rational arithmetic, exercises the missing segment hold, swaps predictions in one group as an explicitly synthetic control (overall passes while group holds), checks immutable policy, invalid Boolean minimum, wrong pin, cross-source compare, deterministic export, rechecksummed false result rejection, restart, wrong HTTP token and duplicate JSON key rejection under Python optimized mode. Seven unchanged original legacy tests cover native boundary behavior.

Original CanaryWeft source and selected original files from StackWeft-catalogue-v0.1.24.zip, public immutable commit 88524c2f9621bdac0cda407095ac058f1d28e9c4, Git blob c21c9f456be477c0c445650217e54dbd91039711, ZIP SHA-256 26eb6680046b5a128133aa0c8ed6c41c1a8574597ebc30a4840c2a13d0630fcf:
https://github.com/mitty93-lang/StackWeft/blob/88524c2f9621bdac0cda407095ac058f1d28e9c4/releases/catalogue/StackWeft-catalogue-v0.1.24.zip

The original CSV derives from CoilGauge published evaluation, with measured outcomes from UCI Combined Cycle Power Plant, Pınar Tüfekci and Heysem Kaya, DOI https://doi.org/10.24432/C5002N, CC BY 4.0; StackWeft estimates, case IDs and temperature bands are existing derived fields. No new model refitting or measurement. Original MIT, notices, README, exact archived fixture/report, engine and tests retained in legacy/. First-party additions carry the included canonical Synthicsoft attribution license. No copied Promptfoo implementation. Original releases remain unchanged. v0.2.0 adds persisted policy/source review, required coverage and portable evidence workflow.
