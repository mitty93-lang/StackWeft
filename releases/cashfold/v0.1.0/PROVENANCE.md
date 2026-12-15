[U.S. Treasury Fiscal Data Daily Treasury Statement](https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/), public U.S. Government aggregate records. Original software and fitted weights MIT. The projection keeps 678 report dates with the full specified four-row TGA schema; earlier legacy account rows without this schema are not recast. The source API encodes these four line items in open_today_bal, including the row named Closing Balance. Withdrawals are positive and subtracted. A modified closing value exists only in the explicit broken test fixture.

    curl -fLG 'https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance' --data-urlencode 'filter=record_date:gte:2022-01-01,record_date:lte:2024-12-31' --data-urlencode 'sort=record_date,account_type' --data-urlencode 'page[size]=5000' -o source.json
    python cashfold.py project source.json > snapshot.json
    python cashfold.py train snapshot.json replay
    diff -r verified-run replay

Official captured source SHA-256 4f1c95edf0c4f0e5aab1bfd8038f31832f6c962baff0cb39fc3140bb42595f22. The bundled fixed aggregate excerpt remains the exact replay input if upstream revises its response.
