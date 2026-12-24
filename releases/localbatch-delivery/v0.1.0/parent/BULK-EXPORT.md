# LocalBatch source-aligned result export (SW-09-07)
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Convert one independently pinned bulk-files result to a local ZIP of
dataset-aligned CSV and exact native JSONL files. Each source dataset has
its own ordered output and original file digest, model version, manifest
pin and row range. The tool validates model-output digests and complete
source coverage before writing; a classifier label is prefixed as text
in CSV, while the JSONL retains the original native prediction object.
It never reads or exports the original input rows.

    python -B bulk_result_bundle.py result.json results.zip --pin RESULT_SHA256
    python -B -m unittest -v test_bulk_result_bundle test_bulk_files

Native qualification: five original held-out input files containing
4,213 rows; every exported JSONL row exactly matches its native output,
and CSV counts agree. Repeated exports byte-identical, wrong result pin,
incomplete row mapping and overwrite rejected. Two native tests pass.
This verifies a separately pinned result, not a new inference or accuracy
score. Keep private model outputs in authorized storage. Private candidate;
parent SHA-256 52bc2e6ef451c5cd5cb1aa5632fc2559c3dfd8f68f8d6c01f0a34abff9f2244d.
