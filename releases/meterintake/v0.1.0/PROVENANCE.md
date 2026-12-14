# Source and replay

Sathishkumar V E, Changsun Shin, and Yongyun Cho, [Steel Industry Energy Consumption](https://archive.ics.uci.edu/dataset/851/steel+industry+energy+consumption), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Real measurements from DAEWOO Steel Co. Ltd., Gwangyang, South Korea. The small embedded fixture is a two-column measured excerpt, and the forecast example contains six prior kWh readings. The full archive is not redistributed here.

```sh
curl -fL 'https://archive.ics.uci.edu/static/public/851/steel+industry+energy+consumption.zip' -o upstream.zip
python forecast.py train upstream.zip replay
cmp replay/weights.json verified-run/weights.json
cmp replay/evaluation.json verified-run/evaluation.json
cmp replay/example.json verified-run/example.json
cmp replay/example-result.json verified-run/example-result.json
```

Upstream SHA-256: d82d28b33780ff1582507fcf08ae764ff648af459d58234370c551e62aadeaef. The pinned source writes every 00:00 row after its nominal date's 23:45. Training validates that pattern and advances midnight to the next date. All 35,040 source rows then form a contiguous time series. The final interval end is January 1, 2019, 00:00, representing the previous day's final quarter-hour. No imputation.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
