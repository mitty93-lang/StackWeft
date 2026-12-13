# CoilGauge | model card

**Version:** 0.1.0 · **Publisher:** Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC · **Weight format:** JSON · **Type:** degree-5 ridge regression

## Use
Energy analytics and regression evaluation on conditions represented by UCI's single full-load combined-cycle plant. Four input keys: `AT` (°C), `V` (cm Hg), `AP` (mbar), `RH` (%). The inference command reports megawatts and rejects nonfinite values and values outside any fitted marginal range. Use the estimates for benchmark analysis, not real-time control, plant dispatch or safety limits. Marginal ranges do not guarantee coverage of all combinations.

## Measured evaluation
The [source dataset](../../releases/plant-output/v0.1.0/DATA-NOTICE.md) has 9,568 measured hourly rows from 2006–2011, published in shuffled order. Exact feature tuples share the same deterministic train, validation or holdout fold, preventing an identical input from crossing a split. The holdout is not chronological and says nothing about other plants or partial-load operation.

- 5,726 initial training rows; 1,874 validation rows; 1,968 held out. Refit the selected model on the training and validation splits.
- Initial linear validation MAE: 3.716 MW. Degree-2 ridge: 3.458 MW. Selected degree-5 ridge: 3.145 MW.
- Final held-out MAE: **3.153 MW**, versus **3.678 MW** for the refit ordinary least squares baseline. RMSE: 4.209 versus 4.717 MW.
- Holdout scores use the exported rounded weights directly, including one row outside a fitted marginal range. Interactive inference rejects that row. No generalization or cross-plant performance claim.
- All weight parameters and feature power tuples fit into about 3.5 kB of plain JSON. Weight loading does not execute a pickle or require a training library.

Run `python inference.py verified-run/example.json` in the extracted release. `verified-run/weights.json` contains all model parameters and `verified-run/evaluation.json` contains the metric record. The paired holdout CSV is included to recompute the aggregate with independent code. Source and weights are MIT. The measured inputs and outcomes are CC BY 4.0.
