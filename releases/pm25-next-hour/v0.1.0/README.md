# StormSill v0.1.0 | StackWeft

**About.** StormSill forecasts fine particulate matter (PM2.5) one hour ahead from recent pollution readings and current weather. It gives environmental-monitoring teams and applied ML researchers a runnable benchmark for deciding whether a model adds value over simply repeating the latest reading. The full model and scoring code run offline. The model predicts a concentration in µg/m³, not an AQI or a public-health recommendation.

**Quick start.** Use Python 3.11 or later from the extracted package:
```sh
python inference.py verified-run/example.json
python -m unittest -q
```
The example prints the forecast next to the latest measured concentration. Copy the shape of the example for a new measurement: PM fields are µg/m³, temperature and dew point are °C, pressure is hPa, rain is mm, wind is m/s, and hour is local 0–23. The forecast needs the latest reading and hour; optional lags and weather values accept JSON null. Example data is measured, not generated.

The package contains complete JSON weights, inference, trainer, measured examples, evaluation and an attribution notice. Follow [the model card](MODEL-CARD.md) to reproduce the published benchmark.

Created by **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.
