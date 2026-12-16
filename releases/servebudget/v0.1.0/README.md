# StackWeft ServeBudget v0.1.0

Run a local inference queue under explicit job and row limits. A pass alternates models in queue-arrival order. Jobs that do not fit stay queued, so an oversized batch does not block another model. Every completed job retains its original model version and stores a checked result receipt.

## Run

Requires Python 3.10+ and a LocalBatch workspace. [Initialize and populate the workspace](LOCALBATCH.md) with the bundled LocalBatch CLI and models, or use a workspace you already operate. Run one operator at a time; do not start a second queue runner against the same database.

```sh
python3 servebudget.py workspace.sqlite --jobs 4 --rows 4000 --per-job 1000
python3 -B -m unittest discover -v
```

The command prints JSON containing per-job receipts and explicit reasons for jobs left queued. A later invocation can use a larger budget. Each job commits individually: if a later job fails, previously committed results stay available via the LocalBatch result command. The limits count rows and jobs, not elapsed time, memory, or remote quotas. This is the local scheduling portion of managed model serving (SW-09-05); it does not deploy a remote service, multi-worker scheduler, or new model.

## Qualification

Three tests use separate CLI processes. With four larger jobs first in the queue, a 500-row pass processes the 237-row job and holds all four larger jobs. A second pass reopens the same database and finishes the remaining 3,976 rows. The result of every job matches the original runner on all 4,213 real held-out inputs. Other tests verify model alternation and that invalid budgets leave every job queued.

See [source and data rights](PROVENANCE.md) and [model cards and limits](MODEL-REUSE.md). The LocalBatch engine and bundled reference inputs come from [its pinned release](https://github.com/mitty93-lang/StackWeft/tree/0b06375483d33ca2ddc90c5273ac53a1ac9b8eda/releases/localbatch/v0.1.0).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
