# GestureBench v0.1.0

GestureBench is an offline workshop tool for people prototyping a switch or gesture input. It reads summaries from recorded eight-channel forearm electromyography (EMG), reports the most likely observed pattern and a second candidate, and flags close scores for a person to review. It does not connect to a wearable, send device commands, establish accessibility suitability, or diagnose a medical condition.

```sh
python gesturebench.py audit verified-run/example.csv
python -m unittest discover -v
``

Extract the release and use Python 3.10 or later. The example contains six authentic feature summaries, one per pattern, without raw traces or participant identifiers. To prepare your own authorized recordings, use `python gesturebench.py summarize ./recording.tsv > ./window-summaries.csv` and then `python gesturebench.py audit ./window-summaries.csv`. The raw TSV header must be `time` then `channel1` through `channel8`, with the same channel order and signal scale as the source MYO research bracelet; it contains no class column. Pre-segment one intended gesture at a time. The CLI uses complete 128-record windows and restarts after a backwards clock or a gap over 100 ms; it does not detect the onset of a gesture. Review gaps are uncalibrated screening aids, not safe input confirmation.

[Model card](MODEL-CARD.md) · [Exact data and training](PROVENANCE.md) · [Citation](CITATION.cff)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft SW-28-04 Accessible interfaces.
