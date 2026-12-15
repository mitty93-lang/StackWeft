# CashFold historical cash-balance model

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

The full model stores fitted median balance changes by weekday and whether it is the last week of the month, with a prior-close fallback for small buckets. It is a historical forecasting benchmark, not an accounting rule or a current forecast. Fit uses 426 pre-2024 report pairs. Chronological 2024 holdout uses 251 report pairs. MAE was 19,415.653386 million dollars versus 22,923.832669 for prior close. The scale remains large in absolute terms. The tool never uses forecast values to pass a real accounting check.

[Exact ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/c2a38f9b426ee0ddb68b54dde082b574035d542d/releases/cashfold/StackWeft-cashfold-v0.1.0.zip) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/c2a38f9b426ee0ddb68b54dde082b574035d542d/releases/cashfold/v0.1.0/verified-run/weights.json)
