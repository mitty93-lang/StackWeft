# HarvestMorph v0.1.0

HarvestMorph helps crop researchers review post-harvest rice-grain measurement files. It checks geometry and duplicate readings, puts questionable records into a review queue, and compares the model's suggested varieties across sample batches you identify. The output is useful for screening a batch before manual inspection. It is not a variety certificate, an estimate of farm yield or an automatic grading decision.

```sh
python harvestmorph.py audit verified-run/example.csv
python harvestmorph.py audit verified-run/example.csv --method major-axis
python -m unittest discover -v
``

Use Python 3.10+ from the extracted ZIP. Provide a CSV with named batch and grain IDs and the seven pre-extracted measurements in the source order. The optional reference class is echoed, never used to decide the result. Batches are declared by the person supplying the data. Review rows are excluded from the displayed shares, and a batch with no remaining rows gets no share. The example uses eight genuine observations assembled into two illustrative groups, not verified harvest lots. `--method major-axis` exposes the simpler baseline for comparison.

[Model card](MODEL-CARD.md) · [Exact data and training](PROVENANCE.md) · [Citation](CITATION.cff)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft SW-25-01 Precision agriculture.
