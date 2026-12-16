# WeatherReplay v0.1.0

WeatherReplay helps a simulation team build a small, reproducible set of realistic weather input sequences. It selects complete observed days for three declared weather families. Every CSV value comes from quality-checked NOAA station observations. It does not interpolate, invent weather values, estimate building load, or produce a forecast.

This is the real-observation scenario preparation subset of StackWeft SW-05-05, Simulation data platforms. It locks thresholds in an earlier reference month and applies them to a separate later observation year. The three example families distinguish hot/bright, warm/humid, and other reference periods. It compares that balanced coverage with a same-budget baseline that simply chooses days with the highest hourly average air temperature. Diversity under those declared labels is not evidence of better simulation error or prediction accuracy.

## First run

Extract the ZIP and use Python 3.10+. The runtime is offline and has no additional dependencies.

    python -B weatherreplay.py produce data/asheville/fixture-plan.json data/asheville/2023-month.txt.gz data/asheville/2024-month.txt.gz simulation-inputs.zip
    python -B weatherreplay.py verify data/asheville/fixture-plan.json data/asheville/2023-month.txt.gz data/asheville/2024-month.txt.gz simulation-inputs.zip
    python -B -m unittest discover -v

The ZIP contains normalized comma-delimited hourly traces and a receipt with source fingerprints, included and excluded days, unchanged measured units, family thresholds, per-trace hashes and baseline counts.

**Asheville 8 SSW, August:** The 2023 reference had 25 eligible days and six rejected by sensor QC. The 2024 replay had 31 eligible days. The selected three days cover all three families and contain 72 independently matched original hours. With the same three-day budget, the heat-only baseline chose three reference-family days and covered neither joint extreme family.

**Austin 33 NW, June:** The 2023 and 2024 samples each had 30 complete QC-passing days. The requested quota (two days per family) remains on HOLD: 0 hot/bright, 1 warm/humid and 2 reference days are emitted as partial evidence. The corpus did not contain sufficient qualifying observations, so no gaps were filled or substituted. Reproduce with the same commands and the Austin paths. Exit 3 is a deliberate HOLD and the report still states exact evidence. Exit 2 rejects malformed or untrusted inputs. Outputs never overwrite existing archives.

## Definitions and original replay

UTC filenames use the **start** of each one-hour measurement interval. NOAA labels report the *end*: an original timestamp of 00:00 belongs to the last hour of the previous UTC date. The software applies this correction before selecting days. It accepts only complete 24-hour UTC days with measured hourly average air temperature (°C), global radiation (W/m²) and relative humidity (%), rejects missing or out-of-range channels, and requires NOAA solar/RH QC flag zero. The sum of hourly average global radiation times one hour has units Wh/m². This is a radiation covariate, not system energy output.

Reference thresholds use nearest-rank quantiles (50th/75th percentiles). A hot/bright day meets both 75th-percentile maximum-hourly-temperature and total irradiation. A warm/humid day meets median maximum-hourly-temperature and 75th-percentile average humidity without already being hot/bright. Other days enter the reference bucket. The constructor ranks warmer eligible days within each bucket deterministically, never replaces an absent family, and reports the heat-only baseline separately. These are observed historical regimes, not regulatory design weather or operational limits.

Source: NOAA/NCEI [U.S. Climate Reference Network](https://www.ncei.noaa.gov/access/crn/products.html), hourly02 [format and archives](https://www.ncei.noaa.gov/pub/data/uscrn/products/hourly02/), [dataset DOI](https://doi.org/10.7289/V5H13007). Yearly originals are CRNH0203-2023/2024-TX_Austin_33_NW.txt and CRNH0203-2023/2024-NC_Asheville_8_SSW.txt in their corresponding official year directories. Archived byte pins are in derive.py. The redistributed compressed fixtures contain unchanged rows filtered to the requested physical UTC month. NOAA is credited; no NOAA endorsement asserted.

To rebuild a fixture from original source, put the exact matching original annual files in a folder with names 2023.txt and 2024.txt, then run **python -B derive.py asheville ORIGINALS regenerated** (or austin). The included full-plan.json for each station qualifies the unmodified annual files, and independent.py compares every exported field and UTC interval against separately parsed NOAA fixed-width rows in SQLite. No trained model, service deployment or automatic device operation.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original tool source MIT; NOAA government-source attribution retained.
