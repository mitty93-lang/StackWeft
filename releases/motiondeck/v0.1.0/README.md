# MotionDeck v0.1.0

MotionDeck helps prototypers review recorded wrist-motion activity from a wearable. It suggests one of five familiar movements for each two-second window and marks close choices for review. It is an offline exercise-detection benchmark, not a wearable app, people tracker, fitness recommendation, or medical monitor.

```sh
python motiondeck.py audit verified-run/example.csv
python -m unittest discover -v
``

Extract and use Python 3.10 or later. The sample includes five real derived windows, one per reference movement. To review a compatible, authorized offline recording with the original right-arm axes and numerical scale, prepare a header-only schema of `ax,ay,az,gx,gy,gz` followed by sampled rows at 50 Hz, then run `python motiondeck.py summarize wrist.csv > wrist-windows.csv` and `python motiondeck.py audit wrist-windows.csv`. The program uses full 100-record windows and reports discarded trailing rows. It does not detect pauses, segment activities, or recognize an unknown activity class. No ECG, identifiers, timestamps, location, chest, ankle, or magnetometer fields are accepted or required.

[Model card](MODEL-CARD.md) · [Exact data and retraining](PROVENANCE.md) · [Citation](CITATION.cff)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft SW-30-02 Wearables and smart accessories.
