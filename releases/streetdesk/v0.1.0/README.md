# StreetDesk v0.1.0

Plan the next week of incoming municipal service requests from a simple daily-count CSV. StreetDesk forecasts citywide workload, compares planned intake with the number of requests your team can review daily, and identifies the dates with uncovered work. It never reads individual complaints, changes agency systems, or determines whose request is served.

```sh
python streetdesk.py plan verified-run/fixture.csv verified-run/weights.json --capacity 160
python streetdesk.py plan verified-run/fixture.csv verified-run/weights.json --capacity 400 --gate
python streetdesk.py plan verified-run/fixture.csv verified-run/weights.json --capacity 0 --gate
```

The first command gives an example review report. With `--gate`, exit 0 means the entered capacity covers the full reported planning demand, exit 1 reports uncovered intake, and exit 2 rejects input or model errors. The fixture ends in 2019; its subsequent dates are an archival inference example, not forecasts for the present. Requires Python 3.10 or newer. Use at least 56 contiguous UTF-8 rows with columns `day,requests` in local dates. Set `--horizon 1` to `7`, `--pin` for a known weight digest, or `--method weekday-median` for the non-fitted comparison.

[Model card](MODEL-CARD.md) · [Data and exact reproduction](PROVENANCE.md)

StackWeft SW-26-04 public service support, only aggregate public-works intake and staffing review. [GOV.UK Chat's documented public-service application](https://www.gov.uk/algorithmic-transparency-records/dsit-gov-dot-uk-chat) (SWO-0312) is a category reference; StreetDesk neither implements a chatbot nor answers residents' questions.
