# StackWeft ImportPilot v0.1.0

Review a source-pinned Python import change and stage a separate candidate without running the input. Existing aliases and unaliased caller bindings stay intact. Strings, comments and unrelated source bytes remain unchanged.

    python3 importpilot.py demo_workflow.py localbatch servingcore --sha256 8fbbdbeb718420bd7e0981759673857d6dd226ef8364bcc2ec873846afb8e6e7

Without `--out`, the command prints a review diff. Add `--out candidate.py` to write a new file on a filesystem with hard-link support. It won't replace existing files. Dynamic imports, wildcard imports, relative imports and selected dotted imports need direct review. Runtime filenames and subprocess strings are not rewritten. Check your new module and execute your reviewed tests separately.

Four isolated tests include equivalent inference after relocating the actual pinned LocalBatch engine to `servingcore.py` without changing its bytes. The rewritten original demo import enabled the owned test harness to resume native scoring of 237 genuine SparseLoom holdout inputs; the exact results matched the direct runner. Other scenarios checked CRLF/Unicode preservation, wrong hashes, invalid syntax, overwrite refusal, and unsupported imports. The production command parses text and never executes the source.

This qualifies one coding-assistant workflow (SW-17-01), not the full category or a new model. Original [LocalBatch provenance](PROVENANCE.md) and [model evidence](MODEL-REUSE.md) are preserved.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
