> Bundled underlying engine reference: the new serving operator uses the same LocalBatch commands.

# LocalBatch v0.1.0

Register, run and safely roll back approved model versions on a workstation. LocalBatch verifies a trusted package digest, stages input under a persistent job ID, scores against the version selected at submission, and commits one complete result with a receipt. You can restart the program without losing queued jobs or mixing up versions.

The same tool runs the included WeightVault F64 safetensors checkpoint and SparseLoom sparse-count JSON model. Support is limited to these documented formats. The release is offline and uses Python 3.10+ and SQLite from the standard library. It does not start a server, fetch weights, execute uploaded code, or expose a generic model runtime.

## Start from a clean download

Extract this ZIP and open a terminal in its root:
```sh
python demo_workflow.py demo-run
python localbatch.py demo-run/demo.sqlite inventory
python localbatch.py demo-run/demo.sqlite result sparseloom-rollback-job
python -m unittest discover -v
```

The demo creates a new directory and drives the public CLI in separate processes. It runs every original held-out input: 237 anonymized CNAE-9 feature rows and 3,976 historical aggregate post-feature rows. It compares every output to both native tools, promotes each model to a deliberately different comparison variant, demonstrates that older queued jobs do not follow a promotion, and restores the original versions and result digests. `demo-run/report.json` records the observed result and `demo.sqlite` is the working job store. Use another output directory if running a second demo.

## Use your own supported package

1. `python localbatch.py jobs.sqlite init`
2. `python localbatch.py jobs.sqlite register ranking 1 PACK_DIRECTORY --pin TRUSTED_MANIFEST_SHA256`
3. `python localbatch.py jobs.sqlite promote ranking 1`
4. `python localbatch.py jobs.sqlite submit april-review ranking input.json`
5. `python localbatch.py jobs.sqlite run april-review`
6. `python localbatch.py jobs.sqlite result april-review`

`input.json` is `{"rows":[...]}`; see the adapter contracts in [REFERENCE.md](REFERENCE.md). Read `demo/pins.json` as the trusted reference for these included demo models. For a different release, match the expected manifest digest from its publisher or an independently verified release receipt, rather than generating a new pin for unchecked files.

Use `status` to inspect a queued job, `promote` to choose a new registered version, `rollback` to restore the previous usable version, and `revoke` to prevent future use of an inactive version. An interrupted process leaves the job queued; call `run` with the same ID. It cannot write a successful receipt before a complete result is committed. A replay of a completed job returns the same saved result. A job re-submitted with the same ID and different input is rejected.

## What this release verifies

- Exact independent native output parity for all **4,213 source-held-out rows**, version promotion and rollback for both formats, and a real process-death restart test.
- Twelve integration tests cover tampered weights, wrong shape, unsupported schemas, conflicting job IDs, revocation and recovery.
- [Per-format runtime and memory measurements](evidence/performance-receipt.json) compare the persistent serving path to the direct native commands. LocalBatch takes longer because it verifies and persists job state. It is for traceability and recovery, not a performance accelerator.

This completes the defined single-workstation offline batch-serving variant of SW-09-07 Model-serving infrastructure. It does not implement managed hosting, distributed serving or other catalogue variants. See [handoff and provenance](PROVENANCE.md), [reference](REFERENCE.md), and the [model reuse card](MODEL-REUSE.md). Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
