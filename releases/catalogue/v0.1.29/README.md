# StackWeft catalogue v0.1.29 and RateLedger

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## About

The catalogue now records 676 named offerings in 30 AI domains and 181 categories. This increment adds 30 primary-source entries, one per domain, and [RateLedger](RATELEDGER.md) for SW-12-03 Cost and capacity accounting. It totals recorded usage and checks budgets from local, auditable rate inputs. Teams can inspect which resources drive a workload's estimated cost without buying cloud service or giving a tool access to a billing account.

## Quick start

Python 3.10+, standard library only.

```sh
python stackweft.py --category SW-12-03 --offerings --format json
python rateledger.py rates.json usage.json --budget warmed USD 0.0002208
python -m unittest discover -v
```

The first command lists cost-metering products and tools, including OpenCost. The second applies a public tariff to measured timings as a worked estimate; it reports 9.2 rounded allocated vCPU-seconds for the warmed group. The [RateLedger guide](RATELEDGER.md) includes the exact provenance, interpretation and supported input. Named market entries are sourced records, not first-party installations. [Coverage ledger](implementation-coverage.json) · [Round 20 sources](cross-domain-round20.json).
