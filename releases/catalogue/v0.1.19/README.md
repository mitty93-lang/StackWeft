# StackWeft Catalogue v0.1.19 with SourceSpool
## About SourceSpool

SourceSpool turns this catalogue into an offline SQLite database for analysts, procurement teams and researchers. Use it to query exact offerings and their supporting sources, integrate market coverage into reports, and verify that a database matches the supplied catalogue. Its source is open so other teams can audit or reuse the index.

### Quick start

```sh
python evidence_index.py build catalogue-v0.1.19.json market.sqlite
python evidence_index.py query market.sqlite --category SW-27-01
python evidence_index.py verify catalogue-v0.1.19.json market.sqlite
```

The query returns the CDAO Assessment and Assurance record and its official source. The index stays local. You can filter by exact domain, category, type or provider; use the returned cursor with `--after` to read the next page. `coverage` reports the number of mapped categories and exact evidence links per domain and type. The read-only query interface uses fixed queries, and the builder never replaces an existing database.

This release adds 30 primary-source offerings, one in each domain. [New records](cross-domain-round10.json). All 181 category records have at least one source-linked offering in this snapshot.


## RelationPack CSV export

RelationPack turns the AI market catalogue into three linked CSV tables for spreadsheets, databases and analysis tools. Each offering retains a stable ID and source, while a separate relationship table shows which categories it matches and the exact evidence behind each match. Buyers and research teams can join, filter and share the same snapshot without losing links when offerings belong to more than one category. Publishing the exporter and schema makes the conversion reproducible and easy to adapt.


## Quick start

Extract the release ZIP and run with Python 3.11+:

```sh
python catalogue_bundle.py build catalogue-tables.zip
python catalogue_bundle.py verify catalogue-tables.zip
```

The bundle contains 181 category rows, 376 offering rows and 384 category-to-offering relationships. The verification command checks the archive checksums, file schema, key uniqueness, references and row counts. It prints the catalogue and package SHA-256 values.

## Reference

Use spreadsheet mode by default. It neutralizes text beginning with formula markers. Use `--raw` for exact machine import into a database; treat its contents as data. Open `metadata.json` for the table keys and snapshot digest. Pass a different snapshot with `--catalogue`. The same source bytes and export mode produce the same ZIP bytes. Build refuses to overwrite an existing destination. Exit 2 reports invalid inputs. Run `python -m unittest discover -q` for qualification. Use the [new source records](cross-domain-round10.json) to audit the new entries.

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.** MIT.
