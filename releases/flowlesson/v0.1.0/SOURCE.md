# USGS study input and rights

[USGS gage 01646500](https://waterdata.usgs.gov/monitoring-location/USGS-01646500/) recorded daily mean discharge in cfs. Historical dates: 1990-01-01 through 2022-12-31. Parameter 00060, statistic 00003. [Daily Values API documentation](https://waterservices.usgs.gov/docs/dv-service/daily-values-service-details/) describes the public service. USGS-produced federal measurements are public domain, with attribution retained; see the [USGS copyright and credits](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits). This release includes a small factual historical exercise; the two full original source downloads are not redistributed.

Retrieve the same request twice, using the two documented carriers:
```text
https://waterservices.usgs.gov/nwis/dv/?sites=01646500&startDT=1990-01-01&endDT=2022-12-31&parameterCd=00060&statCd=00003&format=rdb
https://waterservices.usgs.gov/nwis/dv/?sites=01646500&startDT=1990-01-01&endDT=2022-12-31&parameterCd=00060&statCd=00003&format=json
```

RDB archived bytes SHA-256: `29c5c831542055f91d2f22ab8d9c1b1c9d2f57a4a6e6db5279d83f955898e20b`. WaterML JSON bytes SHA-256: `393ae9abf8aba75e79d337546d7af9fdae3c30b69785cb3ff19e85541970205f`. Upstream metadata/comments may change when queried again. The fit CLI intentionally refuses raw bytes that differ from the supplied starting pin. This immutable package carries the original fitted weights, original hashes, study counts and exact output fixtures regardless of endpoint changes.

Only rows whose qualifier list is exactly approved `A` are kept; `A:e` and `A:R` are excluded by design (not silently adapted). The JSON carrier independently matched 11,801 actual accepted daily values to the RDB carrier. Target examples are selected only when all needed history and the target exist, without interpolation, and partitioned by target date before fit/selection. The split digests hash target dates and readings; the raw archive pin also binds the lagged inputs. No account credentials, new sensors, remote execution, or synthetic measurements were used.
