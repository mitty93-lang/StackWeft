# VowelFacet v0.1.0

Classify real historical British English vowel-feature measurements from speakers the model did not train on. This is an offline reference model for testing compact speech-input classifiers. It uses ten established LPC-derived log-area-ratio features, not raw audio. It returns one of eleven archived sound classes and a distance, not a confidence score, speaker identity or transcript.

```sh
python vowelfacet.py predict verified-run/weights.json verified-run/fixture.json
python -m unittest -v
```

Requires Python 3.10 or newer and no packages. Each vector must contain ten finite numeric values in the published order. [Model card](MODEL-CARD.md) · [Provenance and training](PROVENANCE.md).

This independently fitted model is paired with AnchorAccess in the StackWeft 2026-12-15 06:35 UTC release. It does not perform accessibility auditing. The functional comparison is only a narrow classification component in documented [Google Speech-to-Text](https://cloud.google.com/speech-to-text/docs) (spoken-sound processing); unlike that service, this does not recognize continuous speech or convert speech to text.
