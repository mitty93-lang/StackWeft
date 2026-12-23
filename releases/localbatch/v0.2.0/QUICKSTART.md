# LocalBatch complete local deployment quickstart (SW-09-07)
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Run one command to create an isolated new workspace, register four exact
model versions across two supported data-only adapters, score all five
bundled held-out datasets, export source-aligned results, promote the
comparison versions, make a consistent backup and restore a new workspace.
The restored workspace replays the original version-pinned results
byte-for-byte even after promotion. Independent native CLI references
verify both models' returned outputs.

    python -B deployment_quickstart.py new-demo-directory

The new directory contains the dataset manifest, native-results.json,
results.zip (CSV and JSONL), workspace.sqlite, backup.sqlite,
restored.sqlite, and receipt.json. Keep these data-only artifacts locally.
The directory must not exist. If any step fails, the command fails without
claiming completion; existing directories are not overwritten.

    python -B -m unittest -v test_deployment_quickstart

One native integration run verified 4,213 rows in five datasets, exact
native results and restored replay, and no-overwrite behavior. The script
is an integrated local qualification journey, not a new model or hosted
deployment. Private candidate; independent maintenance review remains
pending. Parent SHA-256
edd06f012d31ede41d858723552bc8d520f73e009e5d37f22f947e982678ba60.
