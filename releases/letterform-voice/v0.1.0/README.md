# LetterForm v0.1.0 | StackWeft

**About.** LetterForm classifies which English letter someone spoke, using already-extracted ISOLET acoustic features. Speech-ML teams can use it as a lightweight reference classifier and reproduce comparisons on speakers excluded from fitting. The model is offline, and its complete weights are readable JSON. It accepts the ISOLET feature representation, not raw recordings, and is not a continuous speech recognizer.

**Quick start** (Python 3.11+; from the extracted package):
```sh
python inference.py verified-run/example.json
python -m unittest -q
```
The first command prints a letter and the winning linear-model score. The score is not a probability. Use feature vectors with the original order and normalization. The [model card](MODEL-CARD.md) documents the measured dataset, test split and reproduction route.

**Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**
