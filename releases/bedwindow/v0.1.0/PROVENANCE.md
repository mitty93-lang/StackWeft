# Official records and exact reproduction

Centers for Disease Control and Prevention, Division of Healthcare Quality Promotion, National Healthcare Safety Network (NHSN), archived Weekly United States Hospitalization Metrics by Jurisdiction, dataset [aemt-mg7g](https://data.cdc.gov/Public-Health-Surveillance/Weekly-United-States-Hospitalization-Metrics-by-Ju/aemt-mg7g/about_data). U.S. federal public aggregate statistics with agency attribution. The program uses no patient, facility, pathogen, or diagnosis field. The archive window uses mandatory reporting dates only and is not current.

- Official endpoint: `https://data.cdc.gov/resource/aemt-mg7g.csv`.
- `$select=jurisdiction,week_end_date,avg_inpatient_beds,avg_inpatient_beds_used,num_hospitals_inpatient_beds,num_hospitals_inpatient_beds_used`.
- `$where=jurisdiction in ('IL','IN','IA','MI','MO','OH','WI') and week_end_date between '2021-01-01T00:00:00' and '2024-04-30T00:00:00'`.
- `$order=jurisdiction,week_end_date`; `$limit=10000`.
- Exact raw response SHA-256 `cc95017f1a8e43a403a283b5cf3ae0f8f057e7b266bb9184f3c9644beb2429d8`. The package includes only the normalized four-column projection `verified-run/source-projection.csv` (1,218 state-weeks), SHA-256 `ea4517934dfdb097fd8b5fda563c4e8bc7c18d74e712a34eae9b783c170d062c`. Authoritative data updates that change the extract must be qualified as a new input; do not substitute versions in this benchmark.

Projection strips the time suffix from the official week-ending date and blanks the entire state-week where the two contributing facility counts differ, the count is zero, one measurement is missing, or occupancy exceeds capacity. Equal reporting counts do not independently prove the exact same facilities reported each metric. Results are ratios of published averages and do not have the authoritative CDC published ratio as ground truth. All 1,218 selected rows passed the projection filter. The worked audit intentionally omits a week to show how absence is reported; it does not assert a source outage.

```sh
# Starting from the included pinned official projection:
python bedwindow.py fit verified-run/source-projection.csv refit
# If also using the separately downloaded exact official API response:
python bedwindow.py project cdc-exact.csv projection-rebuilt.csv
```
Compare all four fitted JSON files under `refit` to `verified-run`; compare the projection by SHA-256 when using the original official download. Original implementation and model coefficients MIT. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
