# RightsPin metadata triage v0.1.0

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

This complete historical model estimates whether a DataCite dataset record declares one recognized, unambiguous rights identifier, using only ten bounded metadata counts and flags. It does not inspect the rights declaration or read the dataset. It is not a source of a license, a permission decision, a consent record, or a gate override.

**Result:** 72/160 correct (45.0%) on four entirely held-out DOI prefixes versus 86/160 (53.75%) for the fit-set majority baseline. Confusion counts: 50 true negatives, 36 false positives, 52 false negatives, 22 true positives. Training used 480 observations from 12 different prefixes. The benchmark is a bounded purposive sample, not a survey of all DataCite records. The model is experimental and not recommended to clear or block any dataset. Use the deterministic declaration audit instead.

The complete learned parameter set is the class counts and per-class categorical-bin counts with Laplace smoothing. Input order: published at or after 2022 (flag), counts for subjects, contributors, related IDs, descriptions, dates, formats, language present (flag), funding references, and alternate identifiers. Counts cap at 9 before binning, model bins at 3. Model output includes a signed log-odds score, not a calibrated probability.

```sh
python rightspin.py predict verified-run/weights.json verified-run/fixture.json
python rightspin.py train data/snapshot.json.gz replay
diff -r verified-run replay
```

[Provenance and licensing](https://github.com/mitty93-lang/StackWeft/blob/91f195fbbe737784ed218e6d5217d2d315df3863/releases/rightspin/v0.1.0/PROVENANCE.md)

[Complete source](https://github.com/mitty93-lang/StackWeft/tree/91f195fbbe737784ed218e6d5217d2d315df3863/releases/rightspin/v0.1.0) · [Download ZIP](https://raw.githubusercontent.com/mitty93-lang/StackWeft/91f195fbbe737784ed218e6d5217d2d315df3863/releases/rightspin/StackWeft-rightspin-v0.1.0.zip) · [Weights](https://github.com/mitty93-lang/StackWeft/blob/91f195fbbe737784ed218e6d5217d2d315df3863/releases/rightspin/v0.1.0/verified-run/weights.json) · [Evaluation](https://github.com/mitty93-lang/StackWeft/blob/91f195fbbe737784ed218e6d5217d2d315df3863/releases/rightspin/v0.1.0/verified-run/evaluation.json)
