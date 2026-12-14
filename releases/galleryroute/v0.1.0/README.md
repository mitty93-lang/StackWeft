# GalleryRoute v0.1.0

**Sort developer-documentation drafts into a reviewable example gallery.** GalleryRoute helps documentation maintainers check whether a local draft fits a known technical section. It reads your title and summary, suggests sections with exact pinned source links, and exports only the assignments a person chooses. It never rewrites a source file, opens a pull request, or runs an example.

## Try it

Extract the ZIP and use Python 3.11 or later. The included case exercises genuine archived gallery-title keywords:

```sh
python galleryroute.py review verified-run/example.json --out review.json
python galleryroute.py export verified-run/example.json review.json verified-run/example-choices.json --out assignment.json
python -m unittest discover -v
```

For your drafts, provide an ID, title and summary, then inspect the results. The suggestions cover six scikit-learn 1.6.1 gallery sections: clustering, ensembles, linear models, miscellaneous, model selection, and support vector machines. Use the choices file to assign only the drafts you reviewed. You can choose another supported section; the export marks it as a manual override. Unknown terms or low separation go to manual review. The tool checks the input and review hashes and refuses to overwrite your previous case file.

## What was verified

On 33 held-out original gallery documents, using the full prose matched the source section **27 times**, versus **18** for a title-only comparator and **9** for the most-common section. Top-three matched **31** versus **26** for titles. The development-selected review gate surfaced suggestions for 25 documents, with 22 first choices matching. This evaluates reproduction of a fixed gallery’s headings, not general documentation quality or automatic acceptance by maintainers.

[Model card](MODEL-CARD.md) · [Source and attribution](PROVENANCE.md) · [Weights](verified-run/weights.json) · [Evaluation](verified-run/evaluation.json)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original code MIT; upstream BSD notice preserved in [THIRD-PARTY-SCIKIT-LEARN.txt](THIRD-PARTY-SCIKIT-LEARN.txt).
