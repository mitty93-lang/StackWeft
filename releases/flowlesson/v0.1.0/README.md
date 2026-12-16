# FlowLesson v0.1.0

Teach why the latest river reading is useful but not always the best forecast. A trainer gives learners an actual historical observation window with its answer withheld. The class can make an estimate, compare it with a local model, and reveal the genuine reading to score all three estimates. Everything runs offline, with standard-library Python 3.10+.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft catalogue SW-20-03, historic forecasting instruction. The model is scoped to USGS station 01646500 and study dates 2017–2022, not live water or emergency decisions.

## Try a complete lesson

From the extracted ZIP:

```sh
python -B flowlesson.py forecast verified-run/weights.json --weights-sha256 dee9c92fd959f798f3ec9f953199db49e6cc74be4cc3818f61a4634016ce3b59 verified-run/exercise.json
python -B flowlesson.py score verified-run/weights.json --weights-sha256 dee9c92fd959f798f3ec9f953199db49e6cc74be4cc3818f61a4634016ce3b59 verified-run/exercise.json verified-run/answer.json --answer-sha256 3dfc327423441900e0f8ce89caca52f266ecb2e4a7658b501727ee893b7c0696 --estimate-cfs 10000
python -B -m unittest discover -v
```

The forecast command does not accept or reveal the answer. An instructor can keep the provided answer JSON separate until every learner has committed an estimate. For another date, download the pinned RDB from [source notes](SOURCE.md), then generate the worksheet with `python -B flowlesson.py lesson usgs.rdb --source-sha256 29c5c831542055f91d2f22ab8d9c1b1c9d2f57a4a6e6db5279d83f955898e20b 2018-01-16`. Use the same invocation with `--instructor-answer` to generate the answer separately. Skip a date the tool holds for missing approved source history; it never fills it in. Use an independently supplied digest for the instructor answer.

The exact fit can be recreated into a new directory with `python -B flowlesson.py fit usgs.rdb --source-sha256 29c5c831542055f91d2f22ab8d9c1b1c9d2f57a4a6e6db5279d83f955898e20b rebuilt`. Use `python -B reconcile.py usgs.rdb usgs.json` to compare both independent USGS representations.

The historical holdout has 1,851 targets. Mean absolute error was 4,783 cfs versus 5,945 for persistence and 8,143 for the month baseline. The [model card](MODEL-CARD.md) details chronological splits, the substantially worse high-flow errors and intended educational use. This implements the univariate forecast interaction described for Chronos-2, not that model's performance or full feature set.
