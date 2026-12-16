# LocalBatch API and operated state

## Registry and pins
Use a local application-created SQLite file. `register` requires a directory with a `registry-manifest.json` and exactly the declared members (no links or extras). It checks the trusted digest, each file's digest and size, the adapter's structural contract and the declared published data-source digest. It stores private copies in the workspace. Moving or changing the original package directory later does not change a registered version. A version cannot be overwritten in place. One adapter contract is allowed per model name.

Supported identifiers are 1–64 lowercase ASCII letters, digits, underscore, dot or hyphen, starting with a letter or digit. `inventory` lists versions, active and previous pointers and registry events. `revoke` requires promoting a different version first and blocks an inactive version from being selected later; completed receipts remain readable.

| Adapter | Data-only model members | Rows |
| --- | --- | --- |
| `weightvault-f64-v1` | One F64 coefficient tensor, exact original schema, portable weight mirror, native manifest and evaluation | Exact keys `type`, `hour` (integer 0–23), `weekend` (Boolean). The type is one of link/photo/status/video. |
| `sparseloom-json-v1` | Exact native sparse model JSON and evaluation | One array of increasing, unique `[feature_index, positive_integer_count]` entries per row, within the model feature width. |

A batch accepts 1–1,000 rows and bounded files. JSON keys cannot be duplicated. Unknown schemas, fields or shapes fail before creating a job. The independent vendor scripts are bundled solely as the two known native reference implementations. The runtime has no plugin or callable-command fields. Output is strict JSON and a validation error exits 2 without normal stdout.

## Job lifecycle and reliability
`submit` commits the exact input digest, row count and selected immutable version. `run` processes only already-queued data. It verifies saved input and the model contents at use, then commits the full result and receipt in one SQLite transaction. A failed transaction does not expose a partial result. Once complete, raw submitted input is removed from the live job row; the receipt stores its digest and the result remains in the database. Database files, SQLite transient journals, backups and outputs should all be treated as local work data. This is not secure deletion or a multiuser isolation service.

The receipt records the version, adapter, input/result SHA-256, model manifest SHA-256, source SHA-256 and row count. A persistent result is not a signature. Local users with filesystem write access to the workspace can modify it, so keep operating-system access control in place and pin external trusted artifacts. The completed lifecycle uses a single logical writer while a batch commits; it is not a concurrent serving scheduler or latency service-level guarantee.

Use `python benchmark.py --loops 11` to independently measure the same measured inputs. Cold time includes launching two LocalBatch commands versus one native command, with registration already done. Warm timing includes the full durable submit/run path versus already-resident native inference. The report carries p50/p95, measured rows/s, warm incremental Python allocated bytes, and on Linux the largest observed single-process RSS high-water mark among the workers. RSS is not cumulative across sequential workers and the warm allocation figure is not RSS. The preserved performance receipt documents one Linux x86-64 run; timings intentionally vary.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
