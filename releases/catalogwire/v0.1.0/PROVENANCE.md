USGS Earthquake Hazards Program, source [FDSN Event service](https://earthquake.usgs.gov/fdsnws/event/1/), accessed 2026-12-14. The training snapshot is the official CSV export of worldwide earthquakes with magnitude at least 5.5, 2018-01-01 through 2023-12-31 23:59:59 UTC, ordered time ascending. Source SHA-256 30ec902609bc48b8f2c51d4b6f0b3921b8f26b862a6eaf0e212882ed106ff162, 525,870 bytes. Only seven factual numerical/indexing fields from 16 rows are bundled. The full original third-party-contributed catalogue export is not redistributed. The original clients and model artifacts are MIT. A later official export may revise historical records.

    curl -fL 'https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&starttime=2018-01-01&endtime=2023-12-31T23%3A59%3A59&minmagnitude=5.5&eventtype=earthquake&orderby=time-asc' -o upstream.csv
    sha256sum upstream.csv
    python catalogwire.py train upstream.csv reproduced
    diff -r verified-run reproduced

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
