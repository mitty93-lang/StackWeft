# PhaseDesk v0.1.0

PhaseDesk helps a research lab prepare independently reviewed motion-phase labels. A coordinator sends separate job packets to two reviewers. Matching submissions produce a final label. A disagreement stays open until a third reviewer adjudicates it; an absent vote stays open. A complete trained model offers separate triage suggestions, never final labels.

This release covers the offline coordination and adjudication subset of StackWeft SW-05-01, Annotation workforces. It supports locally exchanged files and deliberate role separation. The coordinator owns access control and cannot treat a role string as authenticated identity. PhaseDesk does not provide workforce management, concurrent service, or a system for capturing people’s motion.

## Try the complete workflow

Extract the ZIP, open a shell in the extracted directory, and run Python 3.10 or later. No runtime downloads or account are required.

```sh
python phasedesk.py plan out/example.json reviewer-a reviewer-b adjudicator
python phasedesk.py packet out/example.json out/plan.json reviewer-a
python phasedesk.py packet out/example.json out/plan.json reviewer-b
python phasedesk.py suggest out/example.json out/weights.json
python phasedesk.py finalize out/example.json out/plan.json out/votes-a.json out/votes-b.json
python phasedesk.py finalize out/example.json out/plan.json out/votes-a.json out/votes-b.json --adjudication out/votes-adjudication.json
python -m unittest discover -v
```

The first finalization exits 3 with one unresolved case. The second exits 0 and records an adjudicated label. Keep suggestions and submission files separate from reviewer packets. Submit a JSON object with the plan hash, the assigned role, and a mapping from case IDs to archived phase codes (D/H/P/R/S). Invalid input exits 2. The secure custody of those inputs and final outputs is outside the CLI. Identical plan, case and vote bytes produce identical finalization output. Changing cases invalidates an existing plan.

The archive's example rows are rounded feature-wise medians across disjoint ten-row windows of the publisher's processed data. They are integration examples, not evidence of performance on averages. Example votes use majority archival annotations for each window; one vote is deliberately changed to demonstrate disagreement. They are not two human judgments. The package includes no raw source files, images, timestamps or participant identifiers in the review packets.

## Reproduce weights

Install the pinned training-only requirements into a private environment using Python 3.12.16. Download the original full archive from the independently credited UCI record, verify SHA-256 `58e7259cf700fa5001ade8983bea853508c529ede030e97e76decb9952352693`, then run:

```sh
python -m pip install -r requirements-train.txt
python phase_model.py gesture-phase-segmentation.zip replay
```

Compare `replay/weights.json`, `replay/evaluation.json` and `replay/example.json` with `out/`. Training reads only numerical processed feature files and their phase labels, not raw positions, timestamps or source video. The comparison uses exact JSON bytes. See [model card](MODEL-CARD.md) for evaluation and limits.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. The original source and tests use MIT. See [dataset credit](DATA-CREDIT.md) for the original data, aggregation and weight provenance.
