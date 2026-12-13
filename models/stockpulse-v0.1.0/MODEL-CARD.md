# StockPulse model card

**Forecast target:** units purchased for a single product during the next observed week, on the source's original quantity scale. **Model:** pooled two-part estimates for nonzero-week probability and positive purchase size, with product-history smoothing. The complete released table is 2,280 bytes. Only raw historical quantities enter the model; no names, products' coded identities, or normalized full-horizon fields are features.

## Benchmark

Train on W12–W32 inclusive (17,031 product-weeks), select the smoothing/window on W33–W40 (6,488), refit the selected recipe on both (23,519), then score W41–W51 (8,921). Observation histories roll forward: once a held-out week has occurred, its truth can inform the next prediction, but coefficients stay unchanged. The same 811 products occur throughout, so this is future-week validation for known inventory, not a new-product test. Every method scores the same targets with the disclosed inputs.

| Model | MAE units | RMSE units |
| --- | ---: | ---: |
| StockPulse | 2.23109341 | 3.62163679 |
| Four-week average | 2.28987782 | 3.68726149 |
| Croston SBA, 12-week window | 2.33089210 | 3.81513888 |
| Last observed week | 2.72716063 | 4.40288346 |

StockPulse slightly improved on the four-week average here. Its mean error was -0.30387259 units: estimates tended to be low. Purchased units are not unconstrained demand; the archive has no inventory, stockout, price, promotion, holiday, or supplier lead-time fields. No savings or service-level impact was tested. Use as a comparison in planning and not as an order directive.

[Data and training](../../releases/stockpulse/v0.1.0/PROVENANCE.md) · [Complete model lookup table](../../releases/stockpulse/v0.1.0/verified-run/weights.json) · [All validation scores and holdout results](../../releases/stockpulse/v0.1.0/verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Software and original trained model MIT; recorded data and authentic sample CC BY 4.0.
