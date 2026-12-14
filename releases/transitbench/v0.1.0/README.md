# TransitBench v0.1.0

**Review archived transit-candidate measurements and compare a trained model with simple rules.** TransitBench is for astronomy students and analysts checking published Kepler fit summaries. It screens incomplete or out-of-range records, displays agreement between the model and simple radius and signal-to-noise rules, and lets you compare each against recorded disposition labels. It does not discover or confirm planets or request telescope time.

## Run it

Extract the ZIP and use Python 3.11 or later. No account, installation or network access is required for the example.

```sh
python transitbench.py review verified-run/example.json --out review.json
python transitbench.py audit verified-run/example.json review.json verified-run/example-labels.json --out comparison.json
python -m unittest discover -v
```

The input is a batch of archived object IDs and seven numeric fit summaries. Use the exact [field definitions](https://exoplanetarchive.ipac.caltech.edu/docs/API_kepcandidate_columns.html), not converted values. The supplied example includes recorded archive labels only in the separate audit file; they are not model inputs. An omitted fit or value outside the fitted range is not force-scored. A saved review is checked against both the original inputs and the complete model before scoring. Outputs never overwrite a previous file.

## What was verified

On 1,578 support-eligible measurements from stars held out of model development, balanced agreement with the archive was **76.79%** for the model, **74.07%** for fitted radius alone, and **51.23%** for signal-to-noise alone. This evaluates resemblance to the original automated Kepler screening labels on one archive delivery. It does not establish planetary identity, occurrence rates, or behavior on other missions.

[Model card](MODEL-CARD.md) · [Data and reproduction](PROVENANCE.md) · [Complete weights](verified-run/weights.json) · [Evaluation](verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original software MIT; NASA Exoplanet Archive credited in [NOTICE](NOTICE).
