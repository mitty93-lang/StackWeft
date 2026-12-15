# PortStencil v0.1.0

Find concrete Python 2 migration work before rewriting a file. PortStencil scans checked local source for renamed standard-library imports, legacy builtins and common old exception or statement forms. Each finding includes a line, column, token and migration prompt. It does not run or edit the source.

Python 3.10+ and no external packages:
```sh
python portstencil.py scan examples/legacy-source.txt
python portstencil.py scan examples/modern-source.txt --gate
python -m unittest -v
```

Run `scan file.py --gate` in a migration review. It returns 1 for flagged patterns or a Python 3 parse failure, 2 for unreadable or non-tokenizable input, and 0 for a reported clean scan. Without the gate switch it prints the report for manual review. Identifiers can be shadowed, and Python 3 parsing cannot test runtime behavior. Comments and string bodies are not import/call hits. The tool does not fill in replacements automatically, solve full language compatibility, or detect every obsolete API. It scopes one UTF-8 or Python-encoding-cookie file at a time, up to 1 MB.

This covers static migration triage under SW-17-05 Code migration tools. [Python's porting guide](https://docs.python.org/3/howto/pyporting.html) is the first-party reference for the broader task. A separate research model scores the style of archived source features; its result never changes the migration gate.

[Model card and exact limitations](MODEL-CARD.md) · [Sources, credits and reproduction](PROVENANCE.md). Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
