# LocalBatch native bulk scoring — SW-09-07
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

Score multiple already-registered local model inputs in one operation without
manually constructing native batch packets. The request binds the exact
dataset, each model's active version and manifest SHA-256. It automatically
chunks each ordered input to 1,000 rows, atomically submits and executes the
group, independently replays committed results through the existing native
adapters, and returns one ordered merged result per logical model.
The operation either commits all chunks or rolls back. Exact replays remain
bound to the original versions even after a later promotion.

    python -B bulk_score.py workspace.sqlite bulk.json --pin APPROVED_DOCUMENT_SHA256

The input JSON has schema "stackweft.bulk-score.v1", a lowercase batch ID,
and inputs containing model, version, model_pin and rows. Supported formats
and their exact pinning procedure are unchanged from LocalBatch. Example
inputs are bundled under demo/; the integration test builds the approved
bulk request from those files. The aggregate must require 2–32 native chunks,
at most 16 distinct models, and both source and derived packet must fit the
existing 2 MB bound. A new source digest identifies a distinct submission.
No external inference service, listener or arbitrary code execution.

    python -B -m unittest -v test_bulk_score test_workspace_backup

Native evidence: 237 SparseLoom plus 3,976 WeightVault rows across five
chunks; merged outputs equal both native reference CLIs exactly. Fault
during the later model update rolls back all submissions. Bad source pin,
stale new request and duplicate replays are tested. Three tests passed.
Private candidate, parent SHA-256
e70ecfe9acd8ef4c46beb99ca9fbb8804b232f456b32e15f70c8e9418a72bcc2.
