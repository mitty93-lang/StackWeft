# Source and reproduction

[NYC Open Data, 311 Service Requests from 2010 to 2019](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-2019/76ig-c548), source API ID `76ig-c548`. Reused under the [NYC Open Data terms](https://data.cityofnewyork.us/overview/terms-of-use) and [official use FAQ](https://www.nyc.gov/opendata/get-started/FAQs). Original software and model weights are MIT. NYC sources are credited separately and not represented as company-created data.

Only the count of `Street Condition` records per local civil creation day was requested for 2014–2019 inclusive. No underlying request, name, address or coordinates were fetched. Annual JSON response SHA-256 values appear in the packaged data directory. The complete immutable aggregate CSV has 2,191 daily observations. It is a December 2026 capture of the period, not a claim about NYC data revisions.

```sh
for y in 2014 2015 2016 2017 2018 2019; do
  curl -fLG 'https://data.cityofnewyork.us/resource/76ig-c548.json' \
    --data-urlencode '$select=date_trunc_ymd(created_date) as day,count(*) as requests' \
    --data-urlencode "\$where=complaint_type='Street Condition' and created_date >= '$y-01-01T00:00:00' and created_date < '$((y+1))-01-01T00:00:00'" \
    --data-urlencode '$group=day' --data-urlencode '$order=day' --data-urlencode '$limit=400' -o "$y.json"
done
python streetdesk.py project 2014.json 2015.json 2016.json 2017.json 2018.json 2019.json > fresh.csv
cmp fresh.csv data/street-condition-2014-2019.csv
python streetdesk.py train data/street-condition-2014-2019.csv replay
diff -r verified-run replay
```

The snapshot is the reproducible fitting input if NYC updates an API record. Source slicing, timezone treatment, data gates, validation selection and baseline forecasts are implemented in `streetdesk.py`.
