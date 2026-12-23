# ClimateIndex v0.2.0 — Historical reference workbench

Use this offline audit when explaining an annual retrospective comparison without implying that one reference wins every season. It verifies the exact v0.1.1 NOAA vintage calculation against all three bundled official CSVs and the previously shipped weights. It then attributes the difference in absolute errors to calendar quarters and reports month-level win counts by quarter. Neither reference is retrained or selected based on later data.

    python -B error_account.py evidence/vintage-audit.json 3377c346cab5ad841227684bf5fa83d7a38e7cb1657f29e28432d6a7a6f280e0

Use the exact SHA-256 in the archive's manifest for `evidence/vintage-audit.json`. Add `--verify evidence/error-account.json` to check saved output. Positive means the 40-year reference had lower summed absolute error; negative favors the original pooled reference. In the observed 2025 NOAA national series, Q1 favored pooled by 4.57364439 °F of summed errors, but Q2 through Q4 reversed the sign. Annual sum difference +0.39791562 °F. The mean difference is computed from the decimal values shown in the archived monthly report; the earlier annual receipt subtracts two separately rounded means, causing a 0.00000001 °F display difference. Neither calculation is a prediction, regional conclusion, or agency endorsement.

Original methods/data, rights, and citation: [NOAA provenance](PROVENANCE.md) and [model card](MODEL-CARD.md). Attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Retain original notices. Run `python -B -m unittest -q` to check the complete CLI against archived input, exact output and signed difference, and reject a wrong receipt digest.

## Paired month omission sensitivity

The original NOAA data and frozen model are preserved. Reproduce all 79
retained-month comparisons (all 12, each possible 11, each possible 10):
```
python -B month_sensitivity.py evidence/vintage-audit.json 3377c346cab5ad841227684bf5fa83d7a38e7cb1657f29e28432d6a7a6f280e0
python -B -m unittest -v
```
Linear40 had lower absolute error for the full 12-month sample. Omitting
one month: Linear40 wins 7 of 12 subsets, pooled wins 5. Omitting two:
Linear40 wins 30 of 66 subsets, pooled wins 36. These are exhaustive
retrospective subset counts, not probabilities of future performance.
No retraining or default selection. Independent rational summation matches
all 79 cases; all four tests pass. Parent exact source
37d8a137879c245147de973fe320dc50cbaf97ff, ZIP SHA-256
14c93687f123781bc1385d47370fd6e7577c228fe9dd3fb33145454a62040fa1.
The original v0.1.2 archive remains available.


## Complete offline workbench

The release includes the original historical model runtime, exact frozen
weights, official NOAA input snapshots, original training and held-out
evaluation artifacts, the later-vintage audit, quarterly accounting,
and paired month omission sensitivity.

    python -B climate_workbench.py new-audit-directory
    python -B climateindex.py slice 2023-10 2024-03 --reference
    python -B climateindex.py train data/noaa-conus.csv new-original-fit
    python -B -m unittest discover -v

The complete workflow reproduces all four original fitted artifacts
byte-for-byte from the frozen 1895–2024 source. It confirms the original
and later NOAA query bytes, emits 1,572 monthly observed/source rows,
the six frozen retrospective references for the 180 held-out and 12 later
months only, yearly MAE accounting for those 16 years, the exact original
and 2025 reference audit, quarterly and omission sensitivity, and a
file-digest receipt. A rerun in a fresh directory produces identical bytes.
It never trains on 2025 or changes the preselected reference. Yearly MAE
uses exact decimal arithmetic over the displayed monthly values.

This is a complete source-pinned historical national temperature
workbench, not a regional model, future prediction or new trained model
entry. It extends the existing
[ClimateIndex v0.1.2](https://github.com/mitty93-lang/StackWeft/tree/37d8a137879c245147de973fe320dc50cbaf97ff/releases/climateindex/v0.1.2).
Public NOAA data and prior MIT license remain unchanged. New first-party
v0.2.0 material: LicenseRef-NULLIFY-Attribution-1.0 — full license included.
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
https://github.com/mitty93-lang/NULLIFY.

Rebuild: `python -B package_release.py ../ClimateIndex-v0.2.0.zip`.

All 23 native, original, and integrated tests passed; 96 yearly method comparisons independently reconstructed.
