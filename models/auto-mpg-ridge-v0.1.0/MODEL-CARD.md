# Auto MPG Ridge · v0.1.0

**Historical regression benchmark** · **3.63 mpg mean absolute error** · 58 held-out records

**Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**

## Benchmark

A quadratic ridge model predicts city-cycle miles per US gallon from seven recorded vehicle attributes. Normalization was fit on 1970–1978 records. The 1979–1980 validation partition selected the model; the 1981–1982 records were held out until selection finished.

- Training: 1.35 mpg MAE, 278 records.
- Validation: 3.27 mpg MAE, 56 records; linear baseline 4.80 mpg.
- Holdout: 3.63 mpg MAE and 4.42 mpg RMSE, 58 records; linear baseline 4.03 mpg MAE.

Float32 stores all 45 coefficients in 180 raw bytes; changing from float64 shifted validation predictions by at most 5.16e-07 mpg. The complete weights file also embeds normalization parameters, feature order and polynomial degree.

## Load locally

```sh
python inference.py verified-run/weights.json verified-run/example.json
python verify.py
```

Python 3.10+ standard-library inference; NumPy 2.3.5 training. Input order and units: [release guide](https://github.com/mitty93-lang/StackWeft/blob/df09ce271938aa17921a9896ad7e9bc48b2352d0/releases/auto-mpg-ridge/v0.1.0/README.md). [Complete weights](https://github.com/mitty93-lang/StackWeft/blob/df09ce271938aa17921a9896ad7e9bc48b2352d0/releases/auto-mpg-ridge/v0.1.0/verified-run/weights.json) · [Evaluation receipt](https://github.com/mitty93-lang/StackWeft/blob/df09ce271938aa17921a9896ad7e9bc48b2352d0/releases/auto-mpg-ridge/v0.1.0/verified-run/evaluation.json) · [Source](https://github.com/mitty93-lang/StackWeft/tree/df09ce271938aa17921a9896ad7e9bc48b2352d0/releases/auto-mpg-ridge/v0.1.0) · [Downloadable ZIP](https://github.com/mitty93-lang/StackWeft/blob/df09ce271938aa17921a9896ad7e9bc48b2352d0/releases/auto-mpg-ridge/StackWeft-auto-mpg-ridge-v0.1.0.zip).

Weights SHA-256: `738a7aaaff0f5384c077ffd260698604acf48d01d57c786bd547c25a1ddde4ad`  
ZIP SHA-256: `609e37528331ffffd65734d6a654df2e38b9b0fbedef2a63ac933dd97ab79b3a`

## Data and intended use

[R. Quinlan, Auto MPG, UCI](https://doi.org/10.24432/C5859H). [Data notice, source revision and CC BY 4.0 terms](https://github.com/mitty93-lang/StackWeft/blob/df09ce271938aa17921a9896ad7e9bc48b2352d0/releases/auto-mpg-ridge/v0.1.0/DATA-NOTICE.md). StackWeft original software and weights: MIT. Historical benchmark reproduction for portable tabular regression. Model years 1970–1982 only; six rows with missing horsepower dropped. Not a current automotive prediction or regulatory tool.
