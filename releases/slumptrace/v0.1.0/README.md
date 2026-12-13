# SlumpTrace v0.1.0

SlumpTrace checks fresh-concrete laboratory records for repeated ingredient measurements, audits recorded mass and binder ratios, and compares measured flow spread to two historical models. Use it to inspect old lab exports or teach how a workability model performs when evaluated on previously unused batches. It does not predict hardened concrete strength, generate mix recipes, or approve batches for construction.

## Quick start

Download the ZIP, extract it, and run with Python 3.11 or newer:

```sh
python slumptrace.py audit verified-run/example.csv
python slumptrace.py review verified-run/example.csv
python -m unittest discover -v
```

Audit prints recorded slump and flow, binder and total mass, water-to-binder ratios, and groups of records with identical ingredients. Review defaults to the simpler water-only estimate because it scored better on held-out records. It shows measured flow and the absolute residual when the measurement is available. The experimental seven-ingredient prediction is reported separately and withheld if any ingredient is outside its training range. The default estimate is also withheld when water itself is outside the fitted range. The example includes a case with a withheld experimental estimate.

Use a CSV with `batch_id,cement,slag,fly_ash,water,superplasticizer,coarse_aggregate,fine_aggregate`, optionally followed by both `slump_cm,flow_cm`. Ingredient values are in kg per cubic meter. Input checks are for record consistency, not site or materials safety.

**Validation result:** On the 25 reserved measured batches, the seven-ingredient model had 14.60 cm mean absolute error versus **12.63 cm** for the simpler water-only baseline. The experimental model did not improve on that baseline. See the [model card](MODEL-CARD.md), [provenance](PROVENANCE.md), and [weights and measurements](verified-run/).

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
