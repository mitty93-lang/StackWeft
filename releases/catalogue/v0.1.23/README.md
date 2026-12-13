# StackWeft Catalogue v0.1.23 with MarketRelay
## About MarketRelay

MarketRelay serves the market snapshot to a local application over HTTP. Analysts and developers can integrate sourced offering records into dashboards, inventory tools and reports without writing their own parser. Categories and each offering are linked by citation; the service is read-only, takes no external requests and performs none of its own.

### Quick start

With Python 3.11+ in the extracted release, start the API:

```sh
python market_api.py catalogue-v0.1.23.json --port 8775
```

From another terminal: `curl --fail http://127.0.0.1:8775/v1/catalogue` returns counts and the snapshot SHA-256. `/v1/categories` and `/v1/offerings` use limit and after cursor parameters. Use exact domain or type filters for either endpoint and exact provider or category for offerings. Reuse the same filters across pages. Matching ETags return 304, and HEAD returns the same headers without a body. Restart the process after switching source snapshots.

The release adds 30 primary-source entries, one per domain. The catalogue contains 436 offerings and all 181 categories have at least one cited offering.

## About WeftGate

WeftGate checks proposed market entries before curators admit them to the catalogue. It catches recycled IDs, duplicate offerings, duplicate primary sources and missing category citations. The full-round check requires one valid new listing per live domain and all four record types. Curators can stage the entire candidate without changing either input. Publishing the rules makes the intake decision reproducible.

### Quick start

From a repository checkout, run from this directory:

```sh
python intake_gate.py ../v0.1.20/catalogue-v0.1.20.json cross-domain-round12.json --full-round --write-candidate candidate.json
```

The issued round accepts 30 offerings and creates catalogue v0.1.23. The report includes the exact base, proposal and candidate SHA-256 values. Operators review the source links before submission; WeftGate checks their structure and uniqueness without fetching them. Rejected rounds do not write output. The tool never overwrites a candidate and does not publish.

## About SourceSpool

SourceSpool turns this catalogue into an offline SQLite database for analysts, procurement teams and researchers. Use it to query exact offerings and their supporting sources, integrate market coverage into reports, and verify that a database matches the supplied catalogue. Its source is open so other teams can audit or reuse the index.

### Quick start

```sh
python evidence_index.py build catalogue-v0.1.23.json market.sqlite
python evidence_index.py query market.sqlite --category SW-27-01
python evidence_index.py verify catalogue-v0.1.23.json market.sqlite
```

The query returns the CDAO Assessment and Assurance record and its official source. The index stays local. You can filter by exact domain, category, type or provider; use the returned cursor with `--after` to read the next page. `coverage` reports the number of mapped categories and exact evidence links per domain and type. The read-only query interface uses fixed queries, and the builder never replaces an existing database.

This release adds 30 primary-source offerings, one in each domain. [New records](cross-domain-round12.json). All 181 category records have at least one source-linked offering in this snapshot.


## RelationPack CSV export

RelationPack turns the AI market catalogue into three linked CSV tables for spreadsheets, databases and analysis tools. Each offering retains a stable ID and source, while a separate relationship table shows which categories it matches and the exact evidence behind each match. Buyers and research teams can join, filter and share the same snapshot without losing links when offerings belong to more than one category. Publishing the exporter and schema makes the conversion reproducible and easy to adapt.


## Quick start

Extract the release ZIP and run with Python 3.11+:

```sh
python catalogue_bundle.py build catalogue-tables.zip
python catalogue_bundle.py verify catalogue-tables.zip
```

The bundle contains 181 category rows, 436 offering rows and 444 category-to-offering relationships. The verification command checks the archive checksums, file schema, key uniqueness, references and row counts. It prints the catalogue and package SHA-256 values.

## Reference

Use spreadsheet mode by default. It neutralizes text beginning with formula markers. Use `--raw` for exact machine import into a database; treat its contents as data. Open `metadata.json` for the table keys and snapshot digest. Pass a different snapshot with `--catalogue`. The same source bytes and export mode produce the same ZIP bytes. Build refuses to overwrite an existing destination. Exit 2 reports invalid inputs. Run `python -m unittest discover -q` for qualification. Use the [new source records](cross-domain-round12.json) to audit the new entries.

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.** MIT.

## EvidenceWeft: source-backed evidence packets

**About.** AI procurement and model-governance teams often need to pass a short vendor or resource list to someone who did not build it. EvidenceWeft creates a standalone JSON packet of selected market offerings with their recorded providers, observation dates, individual capability citations and the SHA-256 of the exact catalogue used. It fits model and data documentation workflows (SW-15-06). The open package lets reviewers inspect and reproduce the packet offline without sharing unrelated catalogue selections.

**Quick start** (Python 3.11+; from this extracted package):
```sh
python proof_packet.py create SWO-0437 SWO-0451 --out evidence.json
python proof_packet.py verify evidence.json
```
The second command prints `"verified": true` if the packet is identical to a reconstruction from this catalogue file. Choose one to 100 distinct IDs; list them with `python stackweft.py`. Put `--catalogue PATH` before the subcommand to use another snapshot. The packet is never written over an existing path. Verification compares the packet to the pinned local snapshot; it does not re-fetch links or evaluate their vendor claims.

### Catalogue changes in v0.1.23

Added 30 first-party sourced offerings (SWO-0437 to SWO-0466), one per domain. This snapshot records 496 named offerings across 181 categories.

## QuoteWeaver: minimum-cost catalogue coverage

**About.** QuoteWeaver helps an AI procurement team select a set of offerings that meets a project’s requirements, rather than evaluating each vendor in isolation. It uses only the cost numbers and cost evidence the reviewer provides, and the categories actually documented in the catalogue. Its output is a reproducible, cited selection for review, not a sale or a quote from StackWeft.

**Quick start** (Python 3.11+):
```sh
python quote_weaver.py quote-license-fee.json
```
The example finds a zero acquisition-fee portfolio for three categories using licenses of existing public projects. This specific cost unit excludes computing, integration and operating costs. Copy the scenario and replace both the unit and quotes for your own work. Use one shared integer unit (e.g., cents or internal cost points), up to 16 required catalogue category IDs, and up to 100 distinct catalogue offering IDs, each carrying its own HTTPS quote or evidence URL.

When full coverage is feasible, the tool minimizes total cost, then the number of selections, then their stable offering IDs. If there is no complete portfolio within budget, it reports the most covered categories and the missing IDs. Cost and evidence are caller-supplied; opening a source or buying anything is outside this tool. The result includes both input hashes, the selected quote sources and the catalogue's evidence links.

### Changes in v0.1.23

This round adds 30 sourced offerings (SWO-0467 to SWO-0496), one per domain. Catalogue total: 496 named offerings across 181 categories. QuoteWeaver targets SW-29-04, Procurement and vendor selection.
