# ClimateIndex v0.1.2 — Frozen-reference error accounting

Use this offline audit when explaining an annual retrospective comparison without implying that one reference wins every season. It verifies the exact v0.1.1 NOAA vintage calculation against all three bundled official CSVs and the previously shipped weights. It then attributes the difference in absolute errors to calendar quarters and reports month-level win counts by quarter. Neither reference is retrained or selected based on later data.

    python -B error_account.py evidence/vintage-audit.json 3377c346cab5ad841227684bf5fa83d7a38e7cb1657f29e28432d6a7a6f280e0

Use the exact SHA-256 in the archive's manifest for `evidence/vintage-audit.json`. Add `--verify evidence/error-account.json` to check saved output. Positive means the 40-year reference had lower summed absolute error; negative favors the original pooled reference. In the observed 2025 NOAA national series, Q1 favored pooled by 4.57364439 °F of summed errors, but Q2 through Q4 reversed the sign. Annual sum difference +0.39791562 °F. The mean difference is computed from the decimal values shown in the archived monthly report; the earlier annual receipt subtracts two separately rounded means, causing a 0.00000001 °F display difference. Neither calculation is a prediction, regional conclusion, or agency endorsement.

Original methods/data, rights, and citation: [NOAA provenance](PROVENANCE.md) and [model card](MODEL-CARD.md). Attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Retain original notices. Run `python -B -m unittest -q` to check the complete CLI against archived input, exact output and signed difference, and reject a wrong receipt digest.
