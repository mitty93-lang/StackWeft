# StackWeft AI Market Catalogue v0.1.4

The catalogue contains 30 domains, 181 categories, and 41 named offerings. Six new records span all six education categories: tutoring, learning management, simulations, accessibility, curriculum development and workforce training. [First-party sources by capability](education-sources.json).

Run offline with Python 3.10 or later:

```sh
python stackweft.py --offerings --domain education --format json
python stackweft.py --offerings --category SW-20-05 --source-host support.khanacademy.org --format json
python init_catalogue.py
python -m unittest -v
```

When a category, domain or type is selected, the source-host filter checks the citations for matching categories. For older records with only an offering-level source, it uses that source. Without a category, domain or type selection, it checks all citations on the offering. Hostnames are exact and case-insensitive. The programme validates citation URLs without fetching them.

The package contains original taxonomy and mapping records; it does not redistribute source pages or provider training material. The [release evidence](TEST-RESULTS.txt) records the reproduced defect and verification stages.

Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
