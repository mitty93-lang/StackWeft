# Pinned NOAA Physical Sciences Laboratory source

Data provided by the [NOAA Physical Sciences Laboratory](https://psl.noaa.gov/), Boulder, Colorado, United States. Exact published source: [Niño 3.4 monthly SST anomaly table](https://psl.noaa.gov/data/correlation/nina34.anom.data). The source bytes identify area 5°N–5°S, 170°W–120°W, anomalies compared with 1981–2010, °C, and ERSST V6. An older NOAA overview remains labeled V5; the pinned source file's footer says V6 and supplies the [current dataset route](https://psl.noaa.gov/data/timeseries/month/DS/NINO34/). Data are reused under the [official PSL public-domain and citation terms](https://psl.noaa.gov/data/obs/download/Citation.html).

Exact original bytes: [data/noaa-psl-original.dat](data/noaa-psl-original.dat). SHA-256 `1210f88fb9e281b3f1adf180b2238509d0d98b7ba0e88dd12b7e97ab7ee86fea` as retrieved Dec 14, 2026. The file is unchanged. NOAA can update this endpoint; use the included exact snapshot for replay. Input is the historical NOAA analyzed anomaly index, not synthetic values or raw instantaneous observations.

We fit on known consecutive month windows with targets through 1989, select on 1990–2006 targets, and reserve Jan 2007 to Dec 2024 targets. We do not use later rows for training, selection or holdout. For each origin only current and earlier three-month history is queried. The example intentionally withholds one authentic input month to demonstrate fallback; disclosed outcome values remain original. Example JSON numbers are reformatted observed analysis values, while forecasts and derived models are original RouteKeep outputs, not official NOAA forecasts or interpretations.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
