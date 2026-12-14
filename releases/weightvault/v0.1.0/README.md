# WeightVault v0.1.0

WeightVault packages an entire trained checkpoint in the safetensors format with a portable JSON equivalent, an integrity manifest, input contract and benchmark. Load it with a compatible safetensors reader or inspect and run it offline using only Python’s standard library. The verifier rejects corrupt tensor boundaries, tampered files and divergent JSON weights. A matching digest proves content consistency against a trusted package; it is not a digital signature.

    python weightvault.py verify verified-run
    python weightvault.py predict verified-run verified-run/example.json
    python -m unittest -v

The complete model is a reproducible retrospective reference for historical aggregate post reaction counts. Its input is a neutral batch of type, hour and weekend fields. No identities, content, publishing, platform connection or private activity are used.

**Catalogue:** SW-07-03, [OLMo 2 7B (SWO-0293)](https://huggingface.co/allenai/OLMo-2-1124-7B) functional reference for downloadable open checkpoint and reproducible local inference only. This is a small original tabular model, not a language-model clone, hosted repository or full open-weight category implementation.

[Model card](MODEL-CARD.md) · [Provenance](PROVENANCE.md) · [Portable complete weights](verified-run/weights.json)

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
