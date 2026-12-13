# StockPulse v0.1.0

StockPulse helps a supply planner review weekly purchase-quantity histories and get a next-week starting estimate for each product. It treats a blank week as a missing record, not zero purchases. It identifies products with several confirmed zero weeks and withholds estimates when a required recent week is missing. This is a review aid; it does not place orders or infer lost demand.

```sh
python stockpulse.py audit verified-run/example.csv
python stockpulse.py audit verified-run/example.csv --issue 35
python -m unittest discover -v
```

Use Python 3.10+ and run the commands from the extracted ZIP. Supply a CSV whose first field is `Product_Code` followed by consecutive weekly columns `W0,W1,...`. A nonnegative integer is an observed purchase count. An empty cell means the observation is unavailable. Use `--issue` to replay an earlier forecast without reading later observations. The source's full historical `MIN`, `MAX` and normalized columns, if present in the exact official format, are ignored. The sample is an authentic four-product excerpt through W40. The trained model uses the last eight weeks; zeros remain observations.

[Model card](MODEL-CARD.md) · [Provenance and exact retraining](PROVENANCE.md) · [Citation](CITATION.cff)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft SW-23-03 Supply chain forecasting.
