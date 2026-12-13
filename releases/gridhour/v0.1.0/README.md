# GridHour v0.1.0

GridHour audits archived electric-demand records from three distribution networks in Tetouan, Morocco. It catches missing 10-minute intervals, shows the highest observed aggregate demand each day, and predicts one hour ahead using only readings already available at the issue time. It is for examining historical data and benchmarking demand methods, not for grid dispatch or scheduling.

```sh
python gridhour.py audit verified-run/example.csv
python gridhour.py forecast verified-run/example.csv
python -m unittest discover -v
``

Run in the extracted ZIP with Python 3.10+. The included 145 real observations cover a day of the original record. For another archive, use the original Tetouan CSV header/numerical scale. Specify an earlier whole-hour `--issue 2017-11-06T12:00:00` if needed. A forecast requires the issue hour and readings one, 23 and 24 hours earlier; missing lags stop inference instead of being silently replaced. No date timezone conversion or unit conversion is applied. The reports count missing intervals between the first and last data points, without declaring the edges of a partial day missing.

[Model card](MODEL-CARD.md) · [Source and training](PROVENANCE.md) · [Citation](CITATION.cff)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Category SW-25-02 Grid management analytics.
