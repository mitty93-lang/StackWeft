# Data provenance and attribution

Song Chen (2017), [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G), UCI Machine Learning Repository, [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Hourly pollutant readings from Beijing Municipal Environmental Monitoring Center monitoring stations, with matched weather observations. The package redistributes transformed excerpts from held-out measured readings with original station and local time. The full upstream data ZIP is fetched separately; its exact SHA-256 is given in the model card. Changes include selecting lags and weather columns, time-bracketing splits, storing missing values as JSON null and pairing target readings with the previous hour's input.

Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
