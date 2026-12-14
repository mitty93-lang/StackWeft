# TraceSpindle v0.1.0

When a small model behaves differently from a simple rule, TraceSpindle gives you a record of where and why it needs review. It checks archived sensor snapshots, traces the fitted model and a light-only baseline side by side, and flags long gaps, unusual readings and model disagreements. The tool does not include raw sensor values or absolute observation times in its reports.

## First run

Run from the unpacked ZIP with Python 3.10+:

```sh
python tracespindle.py trace verified-run/example.json > trace.json
python tracespindle.py audit verified-run/example.json trace.json
python -m unittest -v
```

The example uses real published historical measurements. Your input is a JSON array of objects with strictly increasing integer `offset_seconds` (relative, not an absolute timestamp) and numeric `temperature_c`, `humidity_pct`, `light_lux`, and `co2_ppm`. The audit recomputes the record against the input and weights. The reports still contain relative event timing and model/threshold-derived classification values; treat them as local technical material, not as an anonymity guarantee. Digest matching is not signature-based authentication.

The fitted model and the light-only baseline are both visible. On the original test files, light-only gave the stronger balanced accuracy: 98.25% vs 96.61% on the first, and 99.37% vs 91.89% on the second. This is a one-room historical comparison. Use the tool to review inference behavior, not to monitor people or control equipment.

[Model card](MODEL-CARD.md) · [Exact data and training](PROVENANCE.md) · [Rights](NOTICE)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
