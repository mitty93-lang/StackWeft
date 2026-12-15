# CashFold v0.1.0

Reconcile published daily Treasury General Account cash statements in integer millions of US dollars. CashFold checks opening plus deposits minus withdrawals against closing, reports the signed difference per date, and rejects out-of-range discrepancies without modifying any data.

    python cashfold.py audit data/treasury.json.gz
    python cashfold.py audit data/broken.json
    python cashfold.py predict verified-run/weights.json verified-run/fixture.json

Python 3.10 or newer. The deliberately changed local case exits 1; malformed inputs exit 2. Default tolerance is two million for reporting rounding; --tolerance can tighten it. The fitted benchmark estimates historical next-report closings and is separate from the accounting identity. No account access, investment recommendation, actual payment or current forecast. StackWeft SW-22-04 financial reporting assistants, narrow offline public cash reconciliation subset.
