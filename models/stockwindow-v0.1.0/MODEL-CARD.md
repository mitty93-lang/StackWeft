# StockWindow ridge forecaster v0.1.0

Complete six-coefficient ridge regression; takes twelve consecutive weekly unit counts and estimates the next four weeks' total. The review tool combines that estimate with actual user stock, arrivals, and a user-selected buffer.

**Capability reference:** [Microsoft Azure Machine Learning demand forecasting](https://learn.microsoft.com/en-us/azure/machine-learning/tutorial-automated-ml-forecast). StockWindow implements a narrower local demand-forecast and decision-review flow using one fixed model. It does not implement AutoML, hosted training, a probability interval, or an autonomous buying service.

The model trains on 4,866 historical product windows from 811 products, before the held-out targets. Chronological test periods began at W40, W44 and W48: 2,433 product windows, same product IDs previously seen in training. Mean absolute error was 6.045087 units versus 6.321003 for the previous-four-week total and 34.279079 for zero. Results do not establish transfer to new products, other retailers or later seasons. These are sales, not unmet demand; promotions and stockouts are not identified.

[Data and rights](../../releases/stockwindow/v0.1.0/PROVENANCE.md) · [All weights](../../releases/stockwindow/v0.1.0/verified-run/weights.json) · [Evaluation](../../releases/stockwindow/v0.1.0/verified-run/evaluation.json). Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
