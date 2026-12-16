# LocalBatch model reuse card

This is a deployment/recovery product release, not a newly trained model release. Both existing complete model formats, controls, and evaluation files are included. Follow their original model cards:

- [SparseLoom count model](https://github.com/mitty93-lang/StackWeft/blob/bc0b216ac9618f62ec94dddc59af0e3f846059/releases/sparseloom/v0.1.0/MODEL-CARD.md). The selected multinomial model matched 225/237 genuine held-out CNAE-9 labels versus 23/237 for the fit-majority comparator. These are anonymized historical numeric frequency vectors, not raw documents. The comparison Bernoulli is solely a version-management fixture from the same data and training split.
- [WeightVault F64 checkpoint](https://github.com/mitty93-lang/StackWeft/blob/44b6480244c0dd03e1f04668491e8fe767d12f9d/releases/weightvault/v0.1.0/MODEL-CARD.md). Its constant global median was the selected historical reference and reached 149.91876 MAE on 3,976 held-out records. The type-conditioned comparison deteriorated to 152.64764 MAE. Serving parity does not establish better forecasting or suitability for new analytics.

LocalBatch confirms that these original runners return exactly the same outputs inside the integrated lifecycle; it does not transfer model performance to an unrelated dataset. Read the [source and pin documentation](PROVENANCE.md), `demo/DATA-EVIDENCE.json`, `demo/pins.json`, and `evidence/workflow-receipt.json` for the deployed formats and benchmark.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
