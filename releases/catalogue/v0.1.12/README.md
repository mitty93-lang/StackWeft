# StackWeft AI Market Catalogue v0.1.12

Thirty source-backed offerings add one listing to each of the 30 domains across all four record types. Twenty-one categories gain their first listing. The catalogue now records 166 offerings across 108 of 181 categories.

```sh
python stackweft.py --overlap SW-11-01 SW-11-02 --format json
python stackweft.py --against ../v0.1.11/catalogue-v0.1.11.json
```

The overlap command compares two exact category IDs. It returns shared and category-only offerings and carries each category's citation into the result. A shared record does not imply equivalent features or availability.

[New source records](cross-domain-round3.json) · [Verification](TEST-RESULTS.txt).

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
