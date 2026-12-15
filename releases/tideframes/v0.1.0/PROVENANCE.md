# Data and exact replay

NOAA Center for Operational Oceanographic Products and Services, station 1612340 Honolulu, public [Data Retrieval API](https://api.tidesandcurrents.noaa.gov/api/prod/) and [NOAA data disclaimer](https://tidesandcurrents.noaa.gov/disclaim.html). Original software and weights are MIT. Government source measurements retain NOAA attribution. The output carries no NOAA endorsement or logo.

The four monthly January–April 2023 source responses use water_level, MLLW, metric, GMT and station 1612340. Every hourly sample is a verified q=v top-of-hour datum preserved in millimetres; no interpolation or imputation. Original full response files are represented by their SHA-256 values in the packaged frozen data. The uncompressed projected snapshot digest is 9ed46cb146d41871ad0ae605d4991f6bf467bc2fa092e9f5adcb5a076dc3c633.

    for mo in 01 02 03 04; do
      end=28
      case "$mo" in 01|03) end=31;; 04) end=30;; esac
      curl -fLG 'https://api.tidesandcurrents.noaa.gov/api/prod/datagetter' --data-urlencode "begin_date=2023${mo}01" --data-urlencode "end_date=2023${mo}$end" --data-urlencode 'station=1612340' --data-urlencode 'product=water_level' --data-urlencode 'datum=MLLW' --data-urlencode 'time_zone=gmt' --data-urlencode 'units=metric' --data-urlencode 'application=StackWeft-TideFrames' --data-urlencode 'format=json' -o "$mo.json"
    done
    python tideframes.py project 01.json 02.json 03.json 04.json > projected.json
    gzip -dc data/noaa-hourly.json.gz > frozen.json
    cmp projected.json frozen.json
    python tideframes.py train frozen.json replay
    diff -r verified-run replay

Parser validation, frame generation and fitting use only the standard library. Independent release verification used FFmpeg and Pillow to decode the emitted GIF, finding 24 distinct frames and an 8-second delay sum.
