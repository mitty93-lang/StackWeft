# CoursePulse v0.1.0

CoursePulse helps a learning-platform administrator check course-wide daily click totals and estimate the number of clicks in the following week. The report separates incomplete weeks from observed zero counts and shows two simple reference forecasts next to the learned one. An administrator can use it to review when course content or support demand may change. It never scores or tracks individual learners.

```sh
python coursepulse.py audit verified-run/example.csv
python coursepulse.py audit verified-run/example.csv --issue 2
python -m unittest discover -v
```

Run in the extracted folder with Python 3.10+. The tool accepts exactly four aggregate CSV fields: `course,presentation,day,clicks`. Days run from 0 to 209 from each official presentation start; regular seven-day weeks begin at day zero. Explicit zero values are observed, while absent days become gaps. The prediction needs at least two entire weeks with no earlier gaps and an issue week no later than week 28. If your input includes the end of week 29, use `--issue 28` to replay the last benchmark-eligible forecast. The sample contains exactly two course presentations, four weeks each, with real click totals.

[Model card](MODEL-CARD.md) · [Data and exact retraining](PROVENANCE.md) · [Citation](CITATION.cff)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft SW-20-02 Learning management add-ons.
