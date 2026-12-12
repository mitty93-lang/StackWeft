# StackWeft AI Market Catalogue v0.1.5

The catalogue has 30 domains, 181 categories and 48 named offerings. Seven new records span all six industrial, logistics and mobility categories. [First-party capability and availability sources](industrial-sources.json).

```sh
python stackweft.py --offerings --domain industrial --format json
python stackweft.py --offerings --category SW-23-01 --availability existing_customers_only --format json
python init_catalogue.py
python -m unittest -v
```

The offline CLI requires Python 3.10+. Use `--availability unrecorded` to find entries without a documented customer access state. Unrecorded does not mean currently open for purchase. Recorded states have a separate first-party citation and effective date. Availability filtering works alongside category and capability citation host filtering. Use JSON for the full nested evidence.

The package contains original mappings and metadata; it does not redistribute provider documentation. [Release evidence](TEST-RESULTS.txt).

Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
