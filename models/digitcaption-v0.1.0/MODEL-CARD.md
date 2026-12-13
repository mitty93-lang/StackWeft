# DigitCaption model card

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## What it does

DigitCaption reads a raw WAV recording and returns a written digit, zero through nine. It implements a narrow instance of audio file transcription, the capability documented in [OpenAI’s file transcription guide](https://developers.openai.com/api/docs/guides/speech-to-text). It does not claim feature or performance parity. Its short-input batch CLI supports review workflows under SW-28-02; the audio-to-text model maps to SW-07-05.

## Test results

After fitting on recordings from four speakers, the model selected its regularization on a fifth speaker and refit using those five speakers. The sixth speaker never entered training or tuning. Results: **474/500 exact digits correct (94.8%)**, vs **404/500 (80.8%)** for the nearest class centroid on the same normalized features and **50/500 (10%)** for a constant-digit baseline. No other speaker or general utterance can be inferred from this one-person test. The model never abstains on otherwise valid audio; use only known isolated digits. Per-class errors appear in the [evaluation record](../../releases/digitcaption/v0.1.0/verified-run/evaluation.json).

## Complete model and reproduction

The release includes [all coefficients and preprocessing constants](../../releases/digitcaption/v0.1.0/verified-run/weights.json), the feature extractor, [real WAV example](../../releases/digitcaption/v0.1.0/verified-run/example.wav), and expected output. The model uses 48 time-aggregated log-mel cepstral features and ten-class logistic regression. Runtime only needs NumPy. Original program source is MIT; model weights and the audio example are CC BY-SA 4.0. See [data notice](../../releases/digitcaption/v0.1.0/MODEL-DATA-NOTICE.md).

Download the [pinned FSDD archive](https://codeload.github.com/Jakobovski/free-spoken-digit-dataset/zip/26eb9aaf76e81b692f806f9140c2d2777410d7a1) as `fsdd.zip`. Install `requirements-training.txt`, then run `python train.py fsdd.zip trained`. The archive is checked before reading. Two independent training runs reproduced every artifact byte-for-byte with NumPy 2.3.5 and scikit-learn 1.8.0; use single-thread BLAS for byte comparison.

[Immutable weights](https://github.com/mitty93-lang/StackWeft/blob/0b9446416b6b237053b454f5abd8c9476907635c/releases/digitcaption/v0.1.0/verified-run/weights.json) · [Download ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/0b9446416b6b237053b454f5abd8c9476907635c/releases/digitcaption/StackWeft-digitcaption-v0.1.0.zip)
