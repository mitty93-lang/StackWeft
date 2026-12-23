# LocalBatch model-version impact — SW-09-07
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

An offline operator can review how already committed model-version outputs
changed across an identical, independently pinned batch. The tool reports
class-to-class transition counts and signed numeric output distributions,
including direction, mean and nearest-rank tenth, median and ninetieth
percentiles. This helps an operator identify which output families changed
before approving a model change. It does not score accuracy or approve
promotion, and emits no input rows or individual numeric predictions.

Run the complete native test demonstration:

    python -B -m unittest -v test_impact

It exercises the actual LocalBatch registry and CLI, stages the two native
data-only supported formats, runs both versions on all original held-out
inputs, independently compares each result to the native vendor CLI,
and invokes the new read-only result review through its entry point.
For a settled independently approved copy of a LocalBatch SQLite workspace:

    python -B impact.py snapshot.sqlite scope.json --db-sha256 DB_PIN --plan-sha256 PLAN_PIN

The scope is a JSON object with schema stackweft.localbatch-impact.v1 and
pairs containing before and after job IDs. Use independent trusted pins.
Each pair must use the same model name, input hash, row count, adapter and
source provenance, and distinct registry-version manifest pins. Result
receipt and registered artifact bytes are verified. A snapshot with
transaction sidecars, unrelated formats, duplicate scope, crossed inputs or
bad digest is rejected without export. No registry write or dispatch.
Python 3.11+ with SQLite deserialize support.

Five actual paired held-out batches, ten native jobs: 237 SparseLoom rows
produced 19 class transition cells, ten changed classes. 3,976 WeightVault
rows all changed; 1,879 increased, 2,097 decreased; signed deltas p10 -36,
median -36, p90 166, exact mean 26459/497. Four negative controls passed.
These are output changes for the existing historical data-only variants
and are not correctness or generalization scores.

Prior paired aggregate comparison remains historical. This independent
increment adds actual transition distributions and signed magnitude
statistics to version review rather than recreating the prior aggregate.
Recovery lineage: exact older retained rc33 private ZIP, 285158 bytes,
SHA-256 73a2c4d4fc9bfbcd558e34b11ca6602de75a57e31a0cf543cacd8ab09fe3ec1a;
earlier 08:05 archive was unlocated. Parent preserved intact. Source
provenance/data terms in PROVENANCE.md; native original MIT and CC BY
credits retained, new first-party source uses exact repository attribution
license. Private qualification, not managed deployment or public release.

## Atomic guarded rollback
See [guarded rollback](ROLLBACK-GUARD.md) for the operator workflow and native acceptance evidence.

## Atomic multi-model rollback
See [GROUP-ROLLBACK.md](GROUP-ROLLBACK.md) for coordinated two-or-more model switch rollback.

## Durable coordinated rollback receipt
See [GROUP-DURABLE.md](GROUP-DURABLE.md) for idempotent lost-response recovery.

## Read-only receipt status

[Receipt status](RECEIPT-STATUS.md) distinguishes current, mixed, and superseded rollback switch events in a pinned snapshot, including same-version ABA.

## Coordinated promotion

[Group promotion](GROUP-PROMOTION.md) provides reviewed atomic promotion and durable receipt recovery for multiple existing local model versions.

## Atomic multi-model queue submission
[Group submission](GROUP-SUBMIT.md) adds coordinated batch admission and durable original version receipts. Historical ZIP references are in [LINEAGE.md](LINEAGE.md).

## Complete multi-model group output

[Group export](GROUP-EXPORT.md) returns all committed native results from
one reviewed submission in an ordered, replay-verified JSON packet.
The original pinned submission versions are retained across later
promotions; incomplete groups never return partial result JSON.

[Native group execution](GROUP-RUN.md) commits all remaining approved
group jobs together, retaining the original versions and independently
replaying previously finished members.

[Reviewed native group compatibility](GROUP-COMPAT.md) independently
replays matched before/after groups and evaluates explicit per-model
output-change tolerance bounds without promotion or writes.

[Compatibility-bound promotion](GATED-PROMOTION.md) binds reviewed
native output evaluation, exact candidate pins and current switch state
into one real atomic local version transition.

[Reviewed promotion restore](GATED-RESTORE.md) binds native version recovery to the exact prior reviewed promotion.

[Restored group native comparison](RESTORE-ASSURANCE.md) verifies exact outputs after reviewed restoration.

[Reviewed group readmission](GROUP-READMIT.md) creates additional pinned comparison jobs without modifying the original queue.

[Reviewed inactive version retirement](GROUP-RETIRE.md) preserves rollback dependencies and historical native results.

[Combined reviewed promotion and admission](PROMOTE-ADMIT.md) atomically switches tested versions and pins their first batch.

[Reviewed promotion and first execution](PROMOTE-EXECUTE.md) completes the native group in one transaction.

## Portable workspace backup

[Workspace backup and restart](WORKSPACE-BACKUP.md) recovers a consistent offline registry and queued work from a pinned SQLite snapshot.

## Native bulk scoring

[Bulk scoring](BULK-SCORE.md) accepts a single exact multi-model dataset and returns merged ordered native results.

[Native pinned input-file scoring](BULK-FILES.md) accepts a local JSON/CSV dataset manifest.

[Source-aligned native CSV/JSONL result export](BULK-EXPORT.md).

[Complete deployment quickstart](QUICKSTART.md) runs the full isolated native workflow.
