# StackWeft AI Market Browser and Catalogue v0.1.16

## About

The Market Browser turns the catalogue into a single HTML file that buyers, researchers, open-source maintainers, and teams can use to find AI offerings and follow the original provider evidence. Search by name, provider or category, filter by sector and record type, or find categories still missing a named listing. It fills the gap between a raw market JSON file and a hosted catalogue that requires traffic or accounts. Public source and category data let anyone reproduce the browser from the same snapshot or adapt it to an internal market survey.

This release adds 30 sourced listings, one per domain. It records 286 named offerings across 177 of 181 categories; 14 receive a first listing. The remaining four have no recorded listing. The catalogue describes market offerings and is not a licensing statement about third-party products.

## Quick start

Extract the complete release ZIP. From the release folder, use Python 3.11+ and open the generated HTML in a browser:

```sh
python offline_browser.py market.html
```

The page shows 181 category cards. Search for `Gazebo` to see its robotics simulation listing; select **No listing recorded** to see four categories without a named offering. The page loads no remote assets. The individual first-party links open external sources when clicked.

## Reference

Generate from another validated StackWeft snapshot with `--catalogue path/to/catalogue.json`. Generation refuses to overwrite an existing file, which lets teams keep separate immutable views. The displayed SHA-256 identifies the exact input JSON. Without JavaScript, all category cards and source links remain visible and searchable with the browser's find command. Run `python -m unittest discover -q` to reproduce the package tests. Source and catalogue: MIT. New evidence records are in [cross-domain-round7.json](cross-domain-round7.json).

**Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**
