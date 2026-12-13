# DigitCaption v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## About

Turn recordings of individually spoken English digits into text. Use DigitCaption to check short number recordings locally or to compare digit recognition methods. Give it one WAV file per spoken digit. It returns the predicted digit and highlights close calls for a person to review. It does not transcribe sentences, split a recording into separate words, or work as a general assistive speech product.

## Quick start

Extract the ZIP and use Python 3.11+:

```sh
python -m pip install -r requirements.txt
python digitcaption.py verified-run/example.wav
python digitcaption.py verified-run/example.wav verified-run/example.wav --format csv --review-margin 0.5
python -m unittest discover -v
```

The included recording returns digit **0**. Output is JSON by default; use CSV for a spreadsheet. Each file gets an index, a single-digit transcript, the gap between the two strongest scores, and a review flag. The score gap is not a probability. Supply 1–32 files, each 8 kHz, mono, 16-bit PCM WAV up to three seconds. Out-of-vocabulary speech can still produce a digit, so use the tool only for recordings known to contain an isolated digit.

[Model card](MODEL-CARD.md) · [Data and weight terms](MODEL-DATA-NOTICE.md) · [Tests](TEST-RESULTS.txt).
