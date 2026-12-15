# CustodyRoster v0.1.0

An AI governance team can reconcile released model registrations, check which exact weights it actually holds, and find reviews that are missing or due. A new registration is not an approved model. A reviewed model returns to the evidence queue when provenance changes or a file check no longer matches. This covers the local release-inventory and custody subset of SW-15-01, AI inventory services.

The workflow is distinct from LocalBatch (scoring and promotion) and ReleaseGate (benchmarking a release decision). It never deploys, trains, scores, or changes models. It does not require networking, a login or any Python dependencies.

## Try it

Extract the ZIP. Run **python -B demo.py demo.db** in Python 3.10+. This imports two real StackWeft registry and release indexes, checks the genuine included example weight file, and reports the exact change. Choose a new demo database path. Expected: 127 unchanged, PhaseDesk added, none withdrawn, 128 current. The fixture is one immutable file shared by two model registrations. Both registrations match, and the remaining 126 show missing because the ZIP does not ship their files. A separate full local checkout matched all 128 registered weight references. The demonstration does not assign reviewers.

For a real authorized checkout, use **python -B roster.py --help** and each subcommand's help. Obtain SHA-256 pins for the registry and release index through a trusted channel. Supply the immutable source commit and previous accepted commit (none for initial import). The previous commit is a writer guard, not proof of Git ancestry. The importer verifies both supplied digests, joins each weights document, evaluation and ZIP with its model's exact archived release, and refuses an ambiguous reference.

    python -B roster.py inventory.db import COMMIT EXPECTED_PREVIOUS models-index.json REGISTRY_SHA256 publication-index.json RELEASE_INDEX_SHA256
    python -B roster.py inventory.db witness COMMIT /path/to/authorized/quiescent-checkout
    python -B roster.py inventory.db report 2026-12-15
    python -B roster.py inventory.db review COMMIT model-id release-owner-01 2026-12-15 2026-12-22 attested internal-review-receipt-014
    python -B roster.py inventory.db report 2026-12-22
    python -B -m unittest discover -v

The report date filters review evidence and due dates, not the imported snapshot. Absent IDs are separate from documented retirement. Attesting requires matching local evidence for the exact current scope; it is not a performance or deployment approval. Matching is recorded only during the explicit witness command; changes made afterward require a fresh scan. Use an authorized, quiescent directory. SQLite is a local record, not an authenticated service or tamper-proof audit log. Put only non-sensitive receipt references in this local database.

## Provenance

The exact authorized public snapshots are [33c8618](https://github.com/mitty93-lang/StackWeft/tree/33c8618953935d1796d3105de36ad5e6aad6c689) and [5ac08ab](https://github.com/mitty93-lang/StackWeft/tree/5ac08ab7cf40427e47e3b25feb2329c4cc1ba18e). All four original manifests are retained. The unchanged public wine benchmark weights fixture is reused from [c6af7b3](https://github.com/mitty93-lang/StackWeft/blob/c6af7b339143bc99b029b4e6c5ada8af76e03094/releases/real-data-benchmark/v0.1.0/verified-run/weights.json). It retains the upstream [UCI Wine](https://doi.org/10.24432/C5PC7J) source (CC BY 4.0). No training rows are bundled. Existing model metadata retains its original source and rights.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original CustodyRoster code MIT.
