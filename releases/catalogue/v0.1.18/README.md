# StackWeft RelationPack v0.1.18

## About

RelationPack turns the AI market catalogue into three linked CSV tables for spreadsheets, databases and analysis tools. Each offering retains a stable ID and source, while a separate relationship table shows which categories it matches and the exact evidence behind each match. Buyers and research teams can join, filter and share the same snapshot without losing links when offerings belong to more than one category. Publishing the exporter and schema makes the conversion reproducible and easy to adapt.

This release adds 30 sourced offerings, one in each catalogue domain. The catalogue now records 346 offerings across 180 of 181 categories.

## Quick start

Extract the release ZIP and run with Python 3.11+:

```sh
python catalogue_bundle.py build catalogue-tables.zip
python catalogue_bundle.py verify catalogue-tables.zip
```

The bundle contains 181 category rows, 346 offering rows and 354 category-to-offering relationships. The verification command checks the archive checksums, file schema, key uniqueness, references and row counts. It prints the catalogue and package SHA-256 values.

## Reference

Use spreadsheet mode by default. It neutralizes text beginning with formula markers. Use `--raw` for exact machine import into a database; treat its contents as data. Open `metadata.json` for the table keys and snapshot digest. Pass a different snapshot with `--catalogue`. The same source bytes and export mode produce the same ZIP bytes. Build refuses to overwrite an existing destination. Exit 2 reports invalid inputs. Run `python -m unittest discover -q` for qualification. Use the [new source records](cross-domain-round9.json) to audit the new entries.

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.** MIT.
