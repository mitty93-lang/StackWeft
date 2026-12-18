# WeightVault v0.1.1 — Exact offline inference receipt

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Pin the checkpoint manifest and exact prediction-input batch, then replay inference through the same frozen checkpoint and an independent coefficient lookup from its portable JSON. The receipt contains the digest of ordered predictions and model-route counts, not the values, original records, or personal metadata. Supply the pins through an independently trusted channel. They prove consistency, not publisher identity or general validity.

    python -B replay_receipt.py verified-run verified-run/example.json ae95b0811b2fa729a37cff71a3674ee6f867c6b029524555b8261f8321f45613 d9d47b82d0975caa9b54753b90a7c3d057826e7a7e018545d9604b1a0da12589 > replay.json
    python -B replay_receipt.py verified-run verified-run/example.json ae95b0811b2fa729a37cff71a3674ee6f867c6b029524555b8261f8321f45613 d9d47b82d0975caa9b54753b90a7c3d057826e7a7e018545d9604b1a0da12589 --verify replay.json
    python -B -m unittest -q

The existing trained checkpoint deliberately uses the global mode, so all 192 accepted type/hour/weekend combinations take that same route. Agreement confirms reproducible behavior, not differentiated predictions or improved accuracy. The original safetensors, portable JSON, weights and default remain unchanged. See [Model card](MODEL-CARD.md) and [Provenance](PROVENANCE.md).
