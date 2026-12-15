# TideFrames historical harmonic model v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

TideFrames estimates an hourly Honolulu historical sea-level curve in millimetres relative to Mean Lower Low Water. The complete model is a fitted offset and sine/cosine coefficients at seven fixed tidal-scale periods, with the reference timeline and exact dataset digest. A chart distinguishes model output from verified observations. This benchmark is not a NOAA operational tide prediction.

The original measured top-of-hour dataset contains 2,880 observations. January–February fitting uses 1,416 hours, March development uses 744 hours and April heldout uses 720 hours. Development chooses among fixed three-, five- and seven-frequency fits. Fitted April MAE was 43.72 mm versus repeating the same hour of the previous day at 47.46 mm and the mean of the fit period at 145.64 mm. The comparison covers this station and these months only; storms, current anomalies and navigational clearance are outside the artifact.

    python tideframes.py predict verified-run/weights.json verified-run/fixture.json
    python tideframes.py train data/noaa-hourly.json.gz replay
    diff -r verified-run replay

[Archived source and reproduction](https://github.com/mitty93-lang/StackWeft/blob/1469a9a5e576bc1d3bfdf61e829eb1fcfb4eb6ed/releases/tideframes/v0.1.0/PROVENANCE.md)

[Complete source](https://github.com/mitty93-lang/StackWeft/tree/1469a9a5e576bc1d3bfdf61e829eb1fcfb4eb6ed/releases/tideframes/v0.1.0) · [Download ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/1469a9a5e576bc1d3bfdf61e829eb1fcfb4eb6ed/releases/tideframes/StackWeft-tideframes-v0.1.0.zip) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/1469a9a5e576bc1d3bfdf61e829eb1fcfb4eb6ed/releases/tideframes/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/1469a9a5e576bc1d3bfdf61e829eb1fcfb4eb6ed/releases/tideframes/v0.1.0/verified-run/evaluation.json)
