# PaperLoom v0.1.0

PaperLoom helps research librarians and open-science teams add consistent subject tags to incoming papers. Give it titles and available abstracts; it suggests up to three tags from a defined conference taxonomy. Review the shortlist, add or remove tags, and export approved tag records without exporting paper text. It runs locally with Python 3.10+ and does not write to a repository or contact an API.

## First run

From the unpacked ZIP, run the exact demonstration, using real paper titles and the original published subject group assignments:

```sh
python paperloom.py review verified-run/example.json > review.json
python paperloom.py export verified-run/example.json review.json verified-run/example-choices.json
python -m unittest -v
```

For your own batch, provide a JSON array of objects with unique `id`, `title`, and optional `abstract`. The review gives the exact input and weight fingerprints. Copy its SHA-256 into an approval JSON object with `review_sha256` and `choices`; map every ID to a list of supported tag codes. Use an empty list to leave a record untagged. The export refuses changed review bytes, missing decisions, and unknown tags. Reviewer decisions, not the model's ranking, control the output. The digest is reproducibility evidence, not authentication.

On 86 holdout papers containing a supported group, the model put **96 of 154** recorded tags in its first three, versus 69 using titles alone and 42 using the most frequent groups. First choice matched any recorded tag on 48 of the 86 papers. A different trained candidate matched first choice more often (52) but recovered 94 tags in the first three; the released model was selected on development data for recovering tags within the three-item review budget.

[Model card](MODEL-CARD.md) · [Source and rights](PROVENANCE.md) · [Credits](NOTICE)

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
