# RollGate v0.1.0

Use a staged engineering rollout rather than activating a package as soon as it downloads. RollGate starts a local pilot with the pinned candidate, records two independent declared cohort receipts, refuses early or stale promotion, and verifies the exact known-good artifact before recording rollback. It writes no remote state and does not install or execute arbitrary release contents; each CLI call emits the next local state, which a caller must capture, verify and store.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft SW-17-06, scoped local engineering rollout. MIT; standard-library Python 3.10+. No newly fitted model; this is a deterministic release state machine. This is distinct from ReleaseGate's comparison of two models on held-out scores.

```sh
python -B demo_run.py new-run
python -B -m unittest discover -v
python -B rollgate.py expected/initial.json --state-sha256 77d98966f492d8efe6db280d64a40d6f39a58195f1b4acd892e3b201eae755e1 start demo/candidate.zip
```

The demonstration runs the unchanged known ComputeWeave planning and verification CLI against its genuine 14-job duration scenario, checks that it rejects a deliberately altered plan, creates one observation per result, then promotes. It rejects a promotion before receiving observations, reuse of a stale receipt, and a rollback attempt with the wrong bytes. A separately labelled failure control holds. Verified rollback selects the existing exact AccordDesk bytes. Neither package is installed. Required cohort IDs in this version are planning and tamper-rejection; reviewer labels are local roles, not identity attestations.

For repeated use, capture each successful state atomically in caller-owned storage and require independently known pins for the current state, observation bytes and both artifacts. A stale generation is rejected relative to the supplied current state; caller storage is responsible for locking, persistence and preventing rollback of the state record itself. The local verification is a finite pilot, not a certification, permission to operate, or an assertion of production deployment.

The bundled candidate and fallback archives are unchanged originals with their own notices and evidence: ComputeWeave artifact 2ffea70240fd6f3432c6f333b781d3efc263bdd5 and AccordDesk artifact d3d720bb0a28147578e1db9d918c7e34eb3e9755 in the public StackWeft repository. The extracted demo executes only that specific repository-owned candidate pinned in the earlier verification.
