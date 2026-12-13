# SonarLedger v0.1.0

SonarLedger reviews recorded ultrasonic measurements from an indoor mobile robot. It marks duplicated signal patterns and channel readings beyond the fitted range, and reports four historical movement categories for comparison with existing labels. A lab or robotics educator can replay a public trace on an ordinary computer without connecting to the robot. This report does not issue navigation commands or control equipment.

```sh
python sonarledger.py audit verified-run/example.csv
python -m unittest discover -v
``

Use Python 3.10+ from the extracted ZIP. Input is headerless CSV in the original SCITOS G5 sensor order: 24 numerical channels followed by the optional original reference label. Review exceptions appear alongside the descriptive result; the program only counts unflagged records in its summary. The leaf vote gap is a model diagnostic, not a probability or a safety signal. Run on archived files, not live robot outputs. No accounts, additional packages or network connections are used by either CLI command.

[Model card](MODEL-CARD.md) · [Data and reproduction](PROVENANCE.md) · [Citation](CITATION.cff)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. StackWeft category SW-24-03 Edge robotics inference.
