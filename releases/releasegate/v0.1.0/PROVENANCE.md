# Provenance and replay

CNAE-9 by Patrick Ciarelli and Elias Oliveira, [UCI DOI 10.24432/C51G7P](https://doi.org/10.24432/C51G7P), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The bundled original archive is the numeric anonymized feature-and-label corpus, SHA-256 458957518ec4339e0fc456837a96d44419ef81ae61425a6cdf2451112f18fbaa. Original grouped holdout SHA-256 abb8c26396769ed08b9fd9a97950c74e7e254161567b134e0922fe56cf1a36c4.

The exact approved model packs and MIT runtime sources reproduce original [LocalBatch](https://github.com/mitty93-lang/StackWeft/tree/e519c0b6365b0f6c6377dc17c166d29c2e18a983/releases/localbatch/v0.1.0) artifacts: previously trained SparseLoom multinomial and Bernoulli comparison, with the same fitted partition. Both packs are complete. The included experiment starts from a pinned original data-only artifact, not a synthesized new model or model registry addition. The audit has no network calls or executable user-supplied model format.

Replay the bundled decisions, preserving historical timing and recomputing the prediction/label and gate evidence:
```sh
python releasegate.py replay healthy-result.json models/sparseloom-comparison models/sparseloom-published sl-source.zip
python releasegate.py replay regression-result.json models/sparseloom-published models/sparseloom-comparison sl-source.zip
```
Replay does not claim new timing; fresh qualification uses the live gate commands. Original implementation MIT; Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
