# LabelRelay v0.1.0

LabelRelay helps a digit-annotation reviewer work through normalized pen paths. It offers a ranked first pass, puts ambiguous cases first, and prepares a queue tied to the exact input batch and model. Only supplied reviewer decisions enter the label receipt. Unreviewed cases stay open, even if the model's suggestion was strong.

    python labelrelay.py queue verified-run/example.json > review.json
    python labelrelay.py finalize verified-run/example.json review.json verified-run/example-decisions.json
    python -m unittest -v

For a new batch, create a JSON object with schema `labelrelay.cases.v1` and an items list. Each item has a unique id and coordinates, 16 integer values from 0 to 100 representing eight points as x,y pairs. Read the queue, inspect the input record, and create a JSON object with schema `labelrelay.decisions.v1`, that queue ID, and items containing id and digit. Add the `--require-complete` flag to block a downstream command when decisions are missing (exit 3). A malformed or tampered queue returns exit 2. This tool stashes no content, invokes no service, and receives no live pen input.

Example decisions are eight authentic dataset labels replayed as a demonstration, not signatures or evidence of recent human review. Four decisions are deliberately absent.

[Model card](MODEL-CARD.md) · [Source and license](PROVENANCE.md) · [Complete weights](verified-run/weights.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
