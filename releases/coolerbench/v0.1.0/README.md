# CoolerBench v0.1.0

CoolerBench checks saved temperature data from a hydraulic test rig and compares two ways to label its known experimental cooler conditions. Use it to review teaching-lab exports, catch missing samples before comparing cycles, and see whether a more complex classifier adds value. It does not connect to equipment, diagnose a machine in service, or recommend operating changes.

## Try it offline

Extract the ZIP and run with Python 3.11 or newer:

```sh
python coolerbench.py audit verified-run/example.csv
python coolerbench.py review verified-run/example.csv
python coolerbench.py review verified-run/short-example.csv
python -m unittest discover -v
```

The CSV headers are `cycle_id,sample,ts1_c,ts2_c,ts3_c,ts4_c`. A complete cycle has exactly the 60 one-second samples numbered 0–59. Audit reports gaps and temperature ranges. Review gives a default mean-TS2 model and an independently labelled experimental multichannel result. Missing cycles are not estimated; review suppresses candidate labels outside fitted support. The short example removes the last actual sample from each released trace to test that behavior.

Both models classified all 360 held-out stable cycles correctly on the source rig. The simpler model is the default because the multichannel model showed no measured gain. [Model card](MODEL-CARD.md) · [Data provenance](PROVENANCE.md) · [Complete weights and records](verified-run/).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
