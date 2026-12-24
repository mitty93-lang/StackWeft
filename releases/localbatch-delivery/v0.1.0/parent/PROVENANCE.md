# Exact source, rights, and requalification

Original LocalBatch v0.1.0 integration created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC, under its preserved MIT grant. New first-party v0.2.0 additions use LicenseRef-NULLIFY-Attribution-1.0. `vendor/weightvault.py` is the exact first-party MIT implementation from [WeightVault v0.1.0](https://github.com/mitty93-lang/StackWeft/tree/44b6480244c0dd03e1f04668491e8fe767d12f9d/releases/weightvault/v0.1.0). `vendor/sparseloom.py` is the exact first-party MIT implementation from [SparseLoom v0.1.0](https://github.com/mitty93-lang/StackWeft/tree/bc0b216ac9618f62ec94dddc59af0e3f846059/releases/sparseloom/v0.1.0). The `published` demo packages preserve each native model and evaluation file byte-for-byte; only each registry manifest is new.

Numerical example rows come from the published held-out partitions, and retain CC BY 4.0 credits:

- Patrick Ciarelli and Elias Oliveira, [CNAE-9](https://doi.org/10.24432/C51G7P), UCI Machine Learning Repository. Raw corpus SHA-256 `458957518ec4339e0fc456837a96d44419ef81ae61425a6cdf2451112f18fbaa`; exact held-out partition `abb8c26396769ed08b9fd9a97950c74e7e254161567b134e0922fe56cf1a36c4`. Bundled input contains anonymized sparse count vectors, not the original descriptions, entity names, or outcome labels.
- Nassim Dehouche, [Facebook Live Sellers in Thailand](https://doi.org/10.24432/C5R60S), UCI Machine Learning Repository. Raw archive SHA-256 `b8166d06d0376775a026eeee1a929836948bd4e7f84c03f3b1b08a0543df97b1`; exact held-out partition `64e143be276cd34deaa5cc7f81156ecbf4752a38ba56a6101b715b0b983b18f7`. Bundled rows use only the neutral measured type, hour and weekend fields, not original timestamps, platform content, identities, or outcomes.

The comparison versions are explicit rollback targets using existing published benchmark variants on the same original published train partitions: WeightVault's type-conditioned coefficient selection in place of its global fit, and SparseLoom's documented Bernoulli candidate instead of the selected multinomial. These are not new model products, default models or extra registry entries.

```sh
curl -fL 'https://archive.ics.uci.edu/static/public/488/facebook%2Blive%2Bsellers%2Bin%2Bthailand.zip' -o wv-source.zip
curl -fL 'https://archive.ics.uci.edu/static/public/233/cnae+9.zip' -o sl-source.zip
python prepare_demo.py wv-source.zip sl-source.zip demo/models demo-rebuilt
```

Verify every file in `demo-rebuilt` against the bundled `demo/` by SHA-256. The isolated end-to-end and direct native runners run offline against those bundled pins. `evidence/workflow-receipt.json` reproduces byte-for-byte with the same demo path contents independent of directory name; performance metrics are separately measured and not required to be byte-identical. See `LICENSE` and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
