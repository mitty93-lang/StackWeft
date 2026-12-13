# Data and exact retraining

Salam, A., & El Hibaoui, A. (2018). [Power Consumption of Tetouan City](https://doi.org/10.24432/C5B034). UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The example reproduces 145 original rows in their original column layout with normalized line endings; full source is not packaged. We sum the three separate zone values, select a fixed regression using held-out development dates, and measure accuracy on strictly later targets.

1. Fetch the [original ZIP](https://archive.ics.uci.edu/static/public/849/power+consumption+of+tetouan+city.zip), 1,401,688 bytes SHA-256 `3c4bf684161180937043a9fb65701a83d44b740b0d42f0492b6e7aec57ddbbfe`. ZIP member `Tetuan City power consumption.csv`, SHA-256 `ca8b2f30cf07dd872cb7f2aa45dac110ee38dbe5fc5910a6ff4bcc530dae3a40`.
2. Run `python gridhour.py train /path/to/source.zip --out reproduced`. Both hashes are enforced before fitting.
3. Compare generated `weights.json` and `evaluation.json` against the matching files in `verified-run/`. Arrays and canonical JSON represent complete inference state; no network access or serialized executable objects.

The CSV actually has 52,416 measurements although the listing reports 52,417. We count parsed observations, not the header. The publication uses original decoded local timestamps without imposing UTC or inferring the timezone.
