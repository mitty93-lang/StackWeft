# ContextParcel v0.1.0

ContextParcel selects whole evidence records in request order under a byte budget. Each record keeps the SSA source link and archive and row checksums. Omitted records are named with the reason. It never sends the assembled context to a model or service.

    python contextparcel.py assemble verified-run/fixture.json verified-run/weights.json emma liam olivia noah ava james mia benjamin sophia lucas
    python contextparcel.py assemble verified-run/fixture.json verified-run/weights.json emma liam --trained
    python -m unittest -v

The evidence budget counts serialized evidence only, not output envelope bytes or tokens. The example consists of public annual historical SSA aggregate name counts; no person is identified and no attribute of an individual is inferred. An optional expected SHA-256 pin verifies the canonically serialized source fixture before use. Missing and over-budget entries stay explicit.

[Model card](MODEL-CARD.md) · [Provenance](PROVENANCE.md) · [Weights](verified-run/weights.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
