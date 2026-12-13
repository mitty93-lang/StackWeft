# StormSill · Next-hour ambient PM2.5

**Version 0.1.0 · Environmental monitoring and forecasting · Python CPU inference**

StormSill estimates the next hourly PM2.5 concentration at a station from six measured lag values, five surface weather measurements, and local hour. It uses gradient-boosted trees trained on absolute error. JSON contains every branch and leaf; no separate serving engine or tokenizer is required.

| Held-out comparison | MAE (µg/m³) | RMSE (µg/m³) |
|---|---:|---:|
| StormSill | 9.48641635 | 18.22636057 |
| Persistence: repeat current reading | 10.16234876 | 19.43721889 |

**Evidence.** 256,415 initial training pairs and 50,917 validation pairs precede the holdout. The three candidate ensembles were selected by validation MAE and the winner was refit on those first two splits. The final test comprises 101,824 observed station-hours from 12 known Beijing monitoring stations, from March 2016 to February 2017. The input hour and target hour never straddle a split boundary. No weather observation after prediction time enters the model. The test retains observations with missing optional features and excludes pairs that lack a measured present or next-hour PM2.5 value. PM2.5 is nonnegative; predicted values are clipped at zero. Per-station results and the exact held-out data hash are in `verified-run/evaluation.json`.

**Use.** Reproduce a baseline for short-horizon environmental forecasts and test improvements with newer measurements. This benchmark does not establish performance at unseen stations or for current Beijing conditions. Operational use needs validation against present local data and applicable measurement/alert standards.

**Reproduce.** Download the [UCI data ZIP](https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip) as `beijing.zip`. SHA-256: `b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4`. The trainer reads the nested 12-station CSVs; downloaded data is not added to the release ZIP.
```sh
python -m pip install -r requirements-training.txt
OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1 python train.py beijing.zip reproduced
```
Compare the resulting JSON weights and evaluation with `verified-run/`. The release replay used Python 3.12 on Linux x86-64. Model weights and code are MIT; upstream measurement excerpts are CC BY 4.0. See [Data Notice](https://github.com/mitty93-lang/StackWeft/blob/04d52d5d64dfdade20f89889aec205060f4cdcde/releases/pm25-next-hour/v0.1.0/DATA-NOTICE.md).

Created by **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

[Download complete release](https://raw.githubusercontent.com/mitty93-lang/StackWeft/04d52d5d64dfdade20f89889aec205060f4cdcde/releases/pm25-next-hour/StackWeft-pm25-next-hour-v0.1.0.zip) · [Runnable source](https://github.com/mitty93-lang/StackWeft/tree/04d52d5d64dfdade20f89889aec205060f4cdcde/releases/pm25-next-hour/v0.1.0) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/04d52d5d64dfdade20f89889aec205060f4cdcde/releases/pm25-next-hour/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/04d52d5d64dfdade20f89889aec205060f4cdcde/releases/pm25-next-hour/v0.1.0/verified-run/evaluation.json)

Release ZIP SHA-256: `1b4f4381c26ec606db96712c1c333e5dc70a9b62b88b2bfccad462ec8d1f6b4a`.
