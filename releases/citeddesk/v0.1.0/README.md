# CitedDesk v0.1.0

Research local court citations and browse an attributed directory of 57 Creative Commons cases. The directory returns the case title, country, resolution year when recorded, curator tags and public source page. The document index groups repeated neutral citations and preserves original line, column and context. Both commands run offline.

## Run
Python 3.10+ and the standard library. Download and extract the versioned ZIP, then run:
```sh
python citeddesk.py browse --tag Attribution
python citeddesk.py browse Linchôdmapwa --country Belgium
python citeddesk.py index verified-run/example.txt --citation "[2001] HCA 63" --window 2
python -m unittest -v
```

`browse` matches each space-delimited query term case-insensitively across title, country, year and tags, then applies exact optional country and tag filters. Results retain original curator tags, never model suggestions. The directory is a historical copyright/licensing collection, not a comprehensive case-law registry. Follow each case's source link to check the original published material.

`index` takes an authorized UTF-8 plain-text document. It recognizes `[YEAR] REPORTER NUMBER` neutral citations for FCA, FCAFC, HCA and AATA. It does not infer judicial treatment or status, break PDFs into text, or recognize references divided across lines. Positions are one-based Unicode columns. A UTF-8 BOM is excluded from the content digest. Missing matches are valid; malformed input exits 2 without emitting JSON. Normal document processing does not load trained weights.

This adds the local citation, context and curated case browse variant of SW-22-05 Legal research systems. It is narrower than the citation lookup supported by [AustLII LawCite](https://www.austlii.edu.au/lawcite/); CitedDesk does not provide a live citation registry or treat an index as legal advice.

[Model card](MODEL-CARD.md) · [Provenance and exact refit](PROVENANCE.md). The separate model is a reproducible research result; it did not pass the measured holdout and does not affect either normal command.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code and weights MIT; curated Creative Commons metadata CC BY 4.0.
