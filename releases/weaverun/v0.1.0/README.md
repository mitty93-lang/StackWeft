# WeaveRun v0.1.0

Release engineers can use WeaveRun to chain local evidence checks, stop and resume safely, and decide whether an exact set of archives is ready for human publication review. A plan declares which checks depend on which other checks. A failing branch blocks its dependents without preventing independent branches from returning evidence.

This is the bounded local orchestration subset of SW-10-04, Agent workflow frameworks. It accepts three fixed operations: pin a file, verify an archive's internal SHA-256 manifest, or require all declared predecessors. It has no plug-ins, arbitrary shell commands, actions against external systems, agent inference, network access or publication authority. This stage is different from LocalBatch's model scoring, ReleaseGate's model evaluation, SuiteMill's prediction test policy, and CustodyRoster's review lifecycle.

## Run it

Extract the ZIP and open a terminal in that folder (Python 3.10+; no dependencies). The demonstration has six steps covering a pinned release index and two real previously published StackWeft archives. Run the following in a **new** journal:

    python -B weaverun.py demo-plan.json evidence run.db --steps 2
    python -B weaverun.py demo-plan.json evidence run.db
    python -B -m unittest discover -v

After two steps, two complete receipts are durable and the workflow is PENDING. After restart all six steps finish; the result exactly matches DEMO-RESULT.json. The successful demo verifies 34 inner member digests, plus both outer archive digests and the pinned index. A corrupted archive keeps its branch and the terminal decision on HOLD, while the other archive branch completes. A successful check is not approval to publish, proof of original authorship or permission to run archive contents.

For a real workflow, create a JSON plan in the example schema, pin each evidence item through your own trusted process, and supply a fixed local evidence root not modified by untrusted concurrent processes. Start a new journal to reconsider a failure against new evidence. If reviewed evidence changes during a resumed run, the coordinator refuses to use its previous PASS. Keep a previous journal head outside the workspace and pass it as --retained-head to reject missing prefixes. A local digest chain without an independently retained reference cannot rule out a full rewrite. The script never extracts or executes archives.

Exit 0 returns either PENDING or PASS; inspect the status field. Exit 3 is a completed HOLD with step evidence. Exit 2 rejects a malformed plan, altered journal, changed completed input or other unsupported state. The run is local and bounded; parallel branches are logically independent, not concurrently executed.

## Known-source demonstration

Exact public release index [6eea1a9](https://github.com/mitty93-lang/StackWeft/blob/6eea1a94f10fa9d9b4cfc04f8ec410c8d3d2749f/publication/index.json); archives [CustodyRoster](https://raw.githubusercontent.com/mitty93-lang/StackWeft/4c751ce0d95e48b0c835daf5699cc4c9df628925/releases/custodyroster/StackWeft-custodyroster-v0.1.0.zip) and [ReleaseGate](https://raw.githubusercontent.com/mitty93-lang/StackWeft/4ac912249b462dcb64c692aa9ff27dc2b7636e9d/releases/releasegate/StackWeft-releasegate-v0.1.0.zip) are reused unchanged. Their notices preserve existing data and model provenance, licenses and credits. The test suite checks packaging and workflow behavior; no new training or model credit is claimed.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original coordinator source MIT.
