# Source rights and replay

Creative Commons, **Creative Commons Legal Database**, [official site](https://legaldb.creativecommons.org/), archived official source [commit 92f4501906f6471838c762474e2860553f66402f](https://github.com/creativecommons/legaldb-static/tree/92f4501906f6471838c762474e2860553f66402f). Except where noted, published site content is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The release extracts 57 pages' title, country, year and observed tags, with attribution and link back per row. Training uses Creative Commons' case descriptions from the official case pages, not judgments, linked third-party materials, icons, or private data. Summary text is not shipped, except one short adapted Creative Commons case-description sentence from [case 1](https://legaldb.creativecommons.org/en/cases/1/) with CC BY 4.0 preserved. The source page manifest is pinned with SHA-256 `76f902b6d69d8157ce6f293924693d73491098737f89ee8882f9d31205264809`.

The two-occurrence citation fixture contains the case name and neutral citation indexed by the [High Court of Australia catalog entry](https://www.hcourt.gov.au/cases-and-judgments/judgments/judgments-1998-current/australian-broadcasting-corporation-v-lenah-game-meats-pty-ltd). It contains factual bibliographic identifiers, not extracted opinion prose. The Creative Commons case archive is the only training source. The UCI Legal Case Reports archive was not used for the shipped software examples, release weights, evaluation or projections because the repository license card and the archive's internal terms differ.

From the extracted release folder:
```sh
git clone https://github.com/creativecommons/legaldb-static.git cc-source
git -C cc-source checkout --detach 92f4501906f6471838c762474e2860553f66402f
python citeddesk.py fit cc-source refit
```
Compare `weights.json`, `evaluation.json`, `source-pages.json` and `case-index.json` in `refit` to `verified-run`. Archive page digests must match before any weights or evaluation outputs are generated. The separate example results replay through `index` and `replay-model`. MIT covers original code and model coefficients. Credits: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC (original implementation); Creative Commons (reusable source corpus).
