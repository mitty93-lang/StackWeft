# Original NOAA source and exact record selection

NOAA Global Monitoring Laboratory, [Trends in Atmospheric Carbon Dioxide](https://gml.noaa.gov/ccgg/trends/data.html), Mauna Loa monthly atmospheric CO₂ mole fraction data. NOAA GML [supplies its data freely with a request for citation](https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.txt). Credit to NOAA GML and its original collection program; the early C. David Keeling/Scripps component of the source is acknowledged but not fitted. The NOAA input file is not bundled, and its original rights are not represented as our own.

Exact original URL: https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.txt

SHA-256 `e6d6c73cd73eab0ccc27123035a0adeab1a34584b91a06a8e6b82ad4a6664ec6` from Dec 14, 2026, source header creation timestamp Nov 19, 2026. The live address can change as NOAA revises its release. We use the measured monthly average column in ppm, with reported observation days, nonnegative uncertainty and variability markers. Rows labeled by the source as interpolated or without observation-day metadata do not qualify. Rows dated 2022 or later are omitted to keep the benchmark before the temporary movement to Maunakea following the Mauna Loa eruption.

571 months meet the initial measured-record eligibility rule; 195 older or missing-data rows are excluded. The evaluated cohort requires at least ten observed days in the target and relevant seasonal-history months. Target-date ranges: fit before 1996, development 1996–2005, holdout 2006–2021. The public walkthrough reformats a short subset of original NOAA GML values and day counts, and the automatic demonstration decisions are marked “worked-example-only.”

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
