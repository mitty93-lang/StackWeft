# StackWeft AI Market Catalogue v0.1.6

30 domains, 181 categories and 55 named offerings. Seven first-party records cover all six creative-media categories: image and design, music, video, games, localization and production services. [Source records](creative-sources.json).

```sh
python stackweft.py --offerings --domain "Creative media" --format evidence
python stackweft.py --offerings --category SW-19-05 --source-host elevenlabs.io --format evidence
python init_catalogue.py
python -m unittest -v
```

The offline CLI runs on Python 3.10 or newer. Evidence mode emits one row per offering and matched category. It distinguishes category-specific citations from older offering-level sources and applies hostname filters to the citation in each exported row. The package records original mappings and public source links; it does not redistribute provider documentation.

[Release evidence](TEST-RESULTS.txt). Project attribution: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
